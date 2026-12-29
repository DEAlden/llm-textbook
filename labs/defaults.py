"""检查预训练权重所带的生成设置。原始实验使用 1.1，1.0 为单独的敏感性检查。"""
from pathlib import Path
from argparse import ArgumentParser
import json
from budget import generate, report
from real import load, answer
from grounded import SYSTEM, prompt, valid_day
from retrieval import examples, retrieve, ROOT


def contrast(local):
    sampled=generate(local,penalty=1.0)
    t,m=load(local)
    older=json.loads((ROOT/'results/grounded.json').read_text(encoding='utf-8'))['rows']
    dev=[]
    for q,old in zip(examples(),older,strict=True):
        doc=retrieve(q['query'],'year')[0]
        r=answer(t,m,prompt(q['query'],doc),system=SYSTEM,limit=24,penalty=1.)
        dev.append(dict(query=q['query'],answer=r['answer'],length=r['output_length'],
                        changed=r['answer']!=old['year']['answer'],
                        correct=valid_day(r['answer'])==q['date']))
    return dict(penalty=1.,sampled=sampled,year_filtered=dev)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--local',type=Path)
    p.add_argument('--generate',action='store_true')
    a=p.parse_args()
    if a.generate:
        print(json.dumps(contrast(a.local),ensure_ascii=False,indent=2))
    else:
        r=json.loads((ROOT/'results/defaults.json').read_text(encoding='utf-8'))
        for x in [json.loads((ROOT/'results/budget.json').read_text(encoding='utf-8')), r['sampled']]:
            a=report(x['rows'])
            print('至少一个候选正确的题数、生成词元数',sum(row['covered'] for row in a),sum(row['tokens'] for row in a))
        print('第 13 章改变的回答数',sum(row['changed'] for row in r['year_filtered']))
