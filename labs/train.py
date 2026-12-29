"""第 8 章。按条文分组的字符语言建模。输出教学用训练集和验证集曲线。"""
import argparse
from collections import Counter
from pathlib import Path
import json
import math
import torch
import torch.nn.functional as F
from tiny import Config, Decoder, params

ROOT = Path(__file__).resolve().parent
PAD, BOS, EOS, UNK = range(4)


def data():
    articles = (ROOT/'articles.txt').read_text(encoding='utf-8').splitlines()
    assert len(articles) == 143
    train = [s for i, s in enumerate(articles, 1) if i % 5]
    valid = articles[4::5]
    chars = sorted(set(''.join(train)))
    ids = {ch: j+4 for j, ch in enumerate(chars)}
    def encode(lines):
        return [[BOS] + [ids.get(c, UNK) for c in s] + [EOS] for s in lines]
    return chars, encode(train), encode(valid)


def blocks(lines, width):
    # 每块包含至多 width+1 个编号，相邻块重叠一个输入，目标只出现一次。
    pairs = []
    for ids in lines:
        for i in range(0, len(ids)-1, width):
            piece = ids[i:i+width+1]
            pairs.append(piece + [PAD]*(width + 1 - len(piece)))
    x = torch.tensor(pairs, dtype=torch.long)
    assert (x[:, 1:] != PAD).sum().item() == sum(len(s)-1 for s in lines)
    return x[:, :-1], x[:, 1:]


def bigram(train, valid, V, alpha=.01):
    counts = Counter((a, b) for line in train for a, b in zip(line, line[1:]))
    first = Counter(a for line in train for a in line[:-1])
    def score(lines):
        terms = [-math.log((counts[a, b] + alpha)/(first[a] + V*alpha))
                 for line in lines for a, b in zip(line, line[1:])]
        return sum(terms)/len(terms)
    return [score(s) for s in (train, valid)]


def objective(z, target):
    return F.cross_entropy(z.flatten(0, 1), target.flatten(),
                           ignore_index=PAD, reduction='sum')


@torch.no_grad()
def measure(model, pair):
    x, y = pair
    model.eval()
    total = 0.
    for a, b in zip(x.split(32), y.split(32)):
        total += objective(model(a), b).item()
    return total / (y != PAD).sum().item()


@torch.no_grad()
def per_token(model, pair):
    x, y = pair
    model.eval()
    losses = []
    for a, b in zip(x.split(32), y.split(32)):
        losses.append(F.cross_entropy(model(a).flatten(0, 1), b.flatten(),
                                      ignore_index=PAD, reduction='none'))
    return torch.cat(losses).reshape(y.shape).double()


def fit(seed=7, epochs=12, diagnostics=False):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    chars, train, valid = data()
    c = Config(vocab=len(chars)+4)
    model = Decoder(c)
    opt = torch.optim.AdamW(model.parameters(), lr=.003, weight_decay=.01)
    tr, va = blocks(train, c.length), blocks(valid, c.length)
    x, y = tr
    subsets = []
    for lines, (a, b) in ((train, tr), (valid, va)):
        subsets.append(dict(documents=len(lines), chunks=len(b),
                            positions=int((b != PAD).sum()), unknown=int((b == UNK).sum())))
    history = []
    by_epoch = {}
    for epoch in range(epochs+1):
        if epoch:
            model.train()
            for mb in torch.randperm(len(x)).split(16):
                loss = objective(model(x[mb]), y[mb]) / (y[mb] != PAD).sum()
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
                opt.step()
        history.append([epoch, measure(model, tr), measure(model, va)])
        if diagnostics and epoch in (7, 12):
            by_epoch[epoch] = per_token(model, va)
    if diagnostics:
        assert 7 in by_epoch and 12 in by_epoch
        labels = va[1]
        delta = by_epoch[12] - by_epoch[7]
        valid_count = (labels != PAD).sum().item()
        if diagnostics=='prefix':
            seen = (va[0] == UNK).cumsum(dim=1)>0
            upper = {}
            for name,include in [('with_unk',seen), ('without_unk',~seen)]:
                mask = (labels != PAD) & include
                upper[name] = dict(count=int(mask.sum()), average=delta[mask].mean().item(),
                                   contribution=delta[mask].sum().item()/valid_count)
            return dict(seed=seed,groups=upper,total=delta.sum().item()/valid_count)
        return dict(seed=seed, unknown=delta[labels == UNK].sum().item() / valid_count,
                    known=delta[labels >= 4].sum().item() / valid_count,
                    end=delta[labels == EOS].sum().item() / valid_count,
                    total=delta.sum().item() / valid_count)
    return dict(seed=seed, vocab=c.vocab, params=params(c), subsets=subsets,
                bigram=bigram(train, valid, c.vocab), history=history)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', nargs='+', type=int, default=[7, 17, 27])
    ap.add_argument('--epochs', type=int, default=12)
    ap.add_argument('--diagnostics', action='store_true', help='核对第7轮到第12轮的贡献')
    ap.add_argument('--prefix-audit', action='store_true', help='按本块输入中有无未知字符分组')
    args = ap.parse_args()
    if (args.prefix_audit or args.diagnostics) and args.epochs<12:
        ap.error('诊断需训练到第 12 轮')
    if args.prefix_audit:
        args.diagnostics='prefix'
    print(json.dumps([fit(s, args.epochs, args.diagnostics) for s in args.seeds], indent=2))
