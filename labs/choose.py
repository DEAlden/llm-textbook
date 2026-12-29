"""第 20 章。用模型给两个合法日期计分，保持材料和问题不变。"""
import argparse
import json
from pathlib import Path
import torch
from real import load, encode, MODEL, REVISION
from grounded import SYSTEM, prompt
from retrieval import interval, retrieve, examples


@torch.no_grad()
def choose(tok, model, messages, choices):
    context = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    prefix = encode(tok, context)
    suffixes = [encode(tok, y)+[tok.eos_token_id] for y in choices]
    assert len({len(v) for v in suffixes}) == 1
    for text, tail in zip(choices, suffixes):
        assert encode(tok, context+text) == prefix + tail[:-1]
    ids = torch.tensor([prefix + suffix[:-1] for suffix in suffixes])
    hidden = model.model(input_ids=ids, use_cache=False).last_hidden_state
    z = model.lm_head(hidden[:, len(prefix)-1:, :])
    target = torch.tensor(suffixes)
    scores = z.log_softmax(-1).gather(-1, target.unsqueeze(-1)).squeeze(-1)
    ll = scores.sum(-1)
    return dict(chosen=choices[ll.argmax().item()], scores=ll.tolist(),
                length=len(suffixes[0]), choices=choices, prompt=context)


def run(local):
    tok, model = load(local)
    rows = []
    for entry in examples():
        q = entry['query']
        doc = retrieve(q, 'year')[0]
        dates = [v.isoformat() for v in interval(doc['text'])]
        messages = [{'role':'system', 'content':SYSTEM},
                    {'role':'user', 'content':prompt(q, doc)}]
        result = choose(tok, model, messages, dates)
        result.update(query=q, selected=doc['id'], expected=entry['date'])
        rows.append(result)
    return dict(model=MODEL, revision=REVISION, rows=rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--local', type=Path)
    a = p.parse_args()
    print(json.dumps(run(a.local), ensure_ascii=False, indent=2))
