"""第 20 章的补充对照。只在 12 道开发题上改变重复惩罚和日期决策方式。"""
from pathlib import Path
import json
import argparse
import torch
from transformers import RepetitionPenaltyLogitsProcessor
from real import load, encode, MODEL, REVISION
from retrieval import ROOT, examples, retrieve, interval
from grounded import SYSTEM, prompt, valid_day


@torch.no_grad()
def compare(tok, model, text, choices, penalty):
    ctx=tok.apply_chat_template([
        {'role':'system','content':SYSTEM},
        {'role':'user','content':text}], tokenize=False, add_generation_prompt=True)
    ids=tok(ctx, return_tensors='pt', add_special_tokens=False)
    prefix=ids.input_ids[0].tolist()
    stop=[151645,151643]
    out=model.generate(**ids, max_new_tokens=24, do_sample=False, temperature=None,
                       top_p=None,top_k=None, repetition_penalty=penalty, use_cache=True,
                       eos_token_id=stop,pad_token_id=tok.eos_token_id)
    tail=out[0,len(prefix):].tolist()
    ended=tail[-1] in stop
    free=tok.decode(tail,skip_special_tokens=True)
    seqs=[encode(tok,y)+[tok.eos_token_id] for y in choices]
    assert all(encode(tok,ctx+y)==prefix+seq[:-1] for y,seq in zip(choices,seqs))
    assert len(seqs[0])==len(seqs[1]) and seqs[0]!=seqs[1]
    split=next(i for i,(u,v)in enumerate(zip(*seqs))if u!=v)
    ids=torch.tensor([prefix+s[:-1]for s in seqs])
    h=model.model(input_ids=ids,use_cache=False).last_hidden_state[:,len(prefix)-1:,:]
    z=model.lm_head(h)
    processor=RepetitionPenaltyLogitsProcessor(float(penalty))
    logp=[]
    for j in range(len(seqs[0])):
        logits=processor(ids[:,:len(prefix)+j],z[:,j,:].clone())
        logp.append(logits.log_softmax(-1).gather(
            1,torch.tensor([[s[j]]for s in seqs])).flatten())
    logp=torch.stack(logp,dim=-1)
    # 两个候选等长，只有第一次分歧处有两条合法动作，其余位置均被固定。
    total=logp.sum(-1)
    branch=logp[:,split]
    return dict(penalty=penalty,free=free,free_ids=tail,
                stop='eos' if ended else 'length',end_id=tail[-1] if ended else None,
                branch=split,branch_scores=branch.tolist(),sum_scores=total.tolist(),
                constrained=choices[int(branch.argmax())],
                sequence=choices[int(total.argmax())])


def generate(local):
    tok,model=load(local)
    old=json.loads((ROOT/'results/grounded.json').read_text(encoding='utf-8'))['rows']
    targets=json.loads((ROOT/'results/choose.json').read_text(encoding='utf-8'))['rows']
    rows=[]
    for ex,ref,full in zip(examples(),old,targets,strict=True):
        q=ex['query']
        doc=retrieve(q,'year')[0]
        text=prompt(q,doc)
        choices=[d.isoformat()for d in interval(doc['text'])]
        assert text==ref['year']['question']
        options=[compare(tok,model,text,choices,a)for a in (1.,1.1)]
        assert options[1]['free']==ref['year']['answer']
        assert options[0]['sequence']==full['chosen']
        torch.testing.assert_close(torch.tensor(options[0]['sum_scores']),
                                   torch.tensor(full['scores']),atol=2e-5,rtol=1e-5)
        rows.append(dict(query=q,source=doc['id'],date=ex['date'],
                         choices=choices,results=options))
    return dict(model=MODEL,revision=REVISION,rows=rows)


def summarize(rows):
    for j,setting in enumerate([1.,1.1]):
        tests=[r['results'][j] for r in rows]
        assert all(z['penalty']==setting for z in tests)
        print('重复惩罚',setting)
        for k in ['free','constrained','sequence']:
            good=[valid_day(z[k])==row['date']for z,row in zip(tests,rows)]
            print(k,sum(good),[row['source']for row,b in zip(rows,good)if not b])
        print('长度上限',sum(x['stop']=='length'for x in tests))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--generate',action='store_true')
    ap.add_argument('--local',type=Path)
    a=ap.parse_args()
    if a.generate:
        print(json.dumps(generate(a.local),ensure_ascii=False,indent=2))
    else:
        summarize(json.loads((ROOT/'results/conditions.json').read_text(encoding='utf-8'))['rows'])
