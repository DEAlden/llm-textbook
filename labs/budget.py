"""第 12 章。固定候选组，复核候选覆盖、投票与检验器的区别。"""
from collections import Counter
from pathlib import Path
import argparse
import json
import math
import re

# 每个任务的独立输入是总量和单批容量。题意要求最后未满的一批也计数。
CASES = [(101, 20), (120, 20), (1025, 128), (513, 64), (199, 50), (72, 12)]
ROOT = Path(__file__).resolve().parent
SEED = 7


def question(n, cap):
    return (f'有 {n} 份文档，每一批最多处理 {cap} 份。要处理完全部文档，'
            '最少需要多少批？只输出一个整数。')


def parse(text):
    s = text.strip()
    return int(s) if re.fullmatch('[0-9]{1,8}', s) else None


def check(n, cap, y):
    return y is not None and (y-1)*cap < n <= y*cap


def vote(ys):
    counts = Counter(y for y in ys if y is not None)
    # Counter 在票数相同时保留首次出现的值。
    return counts.most_common(1)[0][0] if counts else None


def report(rows):
    stats = []
    for (n, cap), row in zip(CASES, rows, strict=True):
        assert (n, cap) == (row['n'], row['cap'])
        ys = [parse(t) if done else None for t, done in zip(row['texts'], row['ended'], strict=True)]
        assert len(ys) == 5
        ref = (n+cap-1)//cap
        assert all(check(n, cap, y) == (y == ref) for y in ys)
        verified = next((y for y in ys if check(n, cap, y)), None)
        stats.append(dict(n=n, cap=cap, ref=ref, answers=ys,
                          first=ys[0] == ref, vote=vote(ys) == ref,
                          covered=ref in ys, selected=verified == ref,
                          correct=ys.count(ref), tokens=sum(row['lengths'])))
    return stats


def pass_at_k(n, c, k):
    if not (0 <= c <= n and 1 <= k <= n):
        raise ValueError('需要 0 ≤ c ≤ n 且 1 ≤ k ≤ n')
    return 1-math.comb(n-c, k)/math.comb(n, k)


def generate(local, penalty=1.1):
    import torch
    from real import load, MODEL, REVISION
    t, m = load(local)
    torch.manual_seed(SEED)
    rows = []
    for n, cap in CASES:
        prompt = t.apply_chat_template([
            {'role': 'system', 'content': '按要求作答。'},
            {'role': 'user', 'content': question(n, cap)}],
            tokenize=False, add_generation_prompt=True)
        ids = t(prompt, return_tensors='pt', add_special_tokens=False)
        with torch.no_grad():
            seq = m.generate(**ids, do_sample=True, temperature=.8, top_p=.95,
                             top_k=0, repetition_penalty=penalty, max_new_tokens=12, num_return_sequences=5,
                             eos_token_id=t.eos_token_id, pad_token_id=t.eos_token_id)
        tails = [v[ids.input_ids.size(1):].tolist() for v in seq]
        done = [t.eos_token_id in v for v in tails]
        lengths = [v.index(t.eos_token_id)+1 if finished else len(v)
                   for v, finished in zip(tails, done)]
        texts = [t.decode(v[:k], skip_special_tokens=True) for v,k in zip(tails,lengths)]
        rows.append(dict(n=n, cap=cap, prompt=prompt, texts=texts,
                         ended=done, lengths=lengths, input_length=ids.input_ids.size(1)))
    return dict(model=MODEL, revision=REVISION, seed=SEED, rows=rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--generate', action='store_true', help='实际加载模型，重新采样')
    p.add_argument('--local', type=Path)
    a = p.parse_args()
    if a.generate:
        result = generate(a.local)
        report(result['rows'])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        rows = json.loads((ROOT/'results/budget.json').read_text(encoding='utf-8'))['rows']
        info = report(rows)
        for item in info:
            print(item)
        print('各题六项统计的合计', {k:sum(r[k] for r in info)
              for k in ('first', 'vote', 'covered', 'selected', 'correct', 'tokens')})
