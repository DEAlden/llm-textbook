"""第 10 章。在本地模型的末两层值投影上训练低秩更新。只读原始权重。"""
from pathlib import Path
import json
import argparse
import torch
from torch import nn
import torch.nn.functional as F
from real import load, encode, MODEL, REVISION

# 教学用例。甲类改期、乙类取消。开发集与第 7 章共用，不当成盲测。
TRAIN = [
    ('展览延期至下周', 0), ('展览取消', 1),
    ('报告会改在周五举行', 0), ('报告会不再举行', 1),
    ('论坛推迟两天举办', 0), ('论坛停止举办', 1),
    ('讲座延期到周一', 0), ('本次讲座取消', 1)
]
DEV = [('研讨会推迟到下月', 0), ('研讨会取消', 1),
       ('比赛改在明年举办', 0), ('比赛不再举办', 1)]


class LowRank(nn.Module):
    def __init__(self, base, rank=4, alpha=4.):
        super().__init__()
        self.base = base
        self.scale = alpha / rank
        # 按行向量右乘书写。PyTorch 内置 Linear 的 weight 按转置方向保存。
        self.A = nn.Parameter(torch.empty(base.in_features, rank))
        self.B = nn.Parameter(torch.zeros(rank, base.out_features))
        nn.init.normal_(self.A, std=.02)

    def forward(self, x):
        return self.base(x) + self.scale * ((x @ self.A) @ self.B)


def make_batch(tok, data):
    ids, labels = [], []
    for text, y in data:
        prompt = '延期标 A，取消标 B。\n'+text+' →'
        row = encode(tok, prompt)
        reply = encode(tok, [' A', ' B'][y])
        assert len(reply) == 1 and encode(tok, prompt+[' A', ' B'][y]) == row + reply
        ids.append(row)
        labels.append(reply[0])
    lengths = torch.tensor([len(row) for row in ids])
    longest = int(lengths.max())
    x = torch.tensor([row + [tok.eos_token_id]*(longest-len(row)) for row in ids])
    return x, lengths-1, torch.tensor(labels)


def scores(model, batch):
    x, last, _ = batch
    # 只取每条无填充前缀的末位置。右侧填充对因果注意力中的此前位置不可见。
    h = model.model(input_ids=x, use_cache=False).last_hidden_state
    return model.lm_head(h[torch.arange(len(x)), last])


def records(z, y, ids):
    logp = z.log_softmax(-1)
    restricted = z[:, ids].softmax(-1)
    correct = (z[:, ids].argmax(-1) == (y == ids[1]).long()).sum()
    return dict(nll=F.nll_loss(logp, y).item(), correct=int(correct),
                full=logp[:, ids].exp().tolist(), prob_a=restricted[:, 0].tolist())


def run(tok, model, seed, steps, objective="full"):
    torch.manual_seed(seed)
    model.requires_grad_(False)
    model.eval()
    train, dev = make_batch(tok, TRAIN), make_batch(tok, DEV)
    ids = [encode(tok, s)[0] for s in [' A',' B']]
    with torch.no_grad():
        before = scores(model, dev)
    blocks = model.model.layers[-2:]
    for b in blocks:
        b.self_attn.v_proj = LowRank(b.self_attn.v_proj)
    active = [p for p in model.parameters() if p.requires_grad]
    assert sum(p.numel() for p in active) == 8192
    with torch.no_grad():
        initial = scores(model, dev)
        torch.testing.assert_close(before, initial)
    opt = torch.optim.AdamW(active, lr=.004, weight_decay=0.)
    history = []
    for step in range(steps+1):
        opt.zero_grad(set_to_none=True)
        z = scores(model, train)
        if objective == "pair":
            loss = F.cross_entropy(z[:, ids], (train[-1] == ids[1]).long())
        else:
            loss = F.cross_entropy(z, train[-1])
        if step in {0, 1, 4, 8, steps}:
            with torch.no_grad():
                v = scores(model, dev)
                history.append(dict(step=step, train=records(z, train[-1], ids),
                                    dev=records(v, dev[-1], ids)))
        if step == steps:
            break
        loss.backward()
        if not step:
            for b in blocks:
                adapter = b.self_attn.v_proj
                assert adapter.A.grad.abs().max() == 0
                assert adapter.B.grad.abs().max() > 0
        opt.step()
    with torch.no_grad():
        diff = float((scores(model, dev) - before).abs().max())
        if steps:
            assert diff > 0
        for b in blocks:
            b.self_attn.v_proj = b.self_attn.v_proj.base
        torch.testing.assert_close(before, scores(model, dev))
    return dict(seed=seed, parameters=sum(p.numel() for p in active),
                max_logit_change=diff, history=history)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--local', type=Path)
    cli.add_argument('--steps', type=int, default=16)
    cli.add_argument('--seeds', type=int, nargs='+', default=[7, 17, 27])
    cli.add_argument('--objective', choices=['full', 'pair'], default='full')
    args = cli.parse_args()
    tokenizer, model = load(args.local)
    runs = [run(tokenizer, model, seed, args.steps, args.objective) for seed in args.seeds]
    print(json.dumps(dict(model=MODEL, revision=REVISION, objective=args.objective, runs=runs), indent=2))
