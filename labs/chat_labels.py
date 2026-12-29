"""第 10 章。按实际聊天模板构造标签，用两条路径核对移位后的平均损失。"""
from pathlib import Path
import json
import argparse
import torch
import torch.nn.functional as F
from real import MODEL, REVISION, load

MESSAGES=[
    {'role':'system','content':'只输出类别。'},
    {'role':'user','content':'讲座改到周五。'},
    {'role':'assistant','content':'改期'},
]


def training_data(tok):
    prefix = tok.apply_chat_template(MESSAGES[:-1],tokenize=True,add_generation_prompt=True)
    full = tok.apply_chat_template(MESSAGES,tokenize=True,add_generation_prompt=False)
    assert full[:len(prefix)] == prefix
    start = len(prefix)
    end = full.index(tok.eos_token_id,start)
    assert tok.decode(full[start:end]) == MESSAGES[-1]['content']
    labels = [-100]*len(full)
    labels[start:end+1] = full[start:end+1]
    assert [i for i,v in enumerate(labels) if v!=-100]==[22,23,24]
    return full,labels


@torch.no_grad()
def check(tok, model):
    full,y = training_data(tok)
    data=torch.tensor([full])
    target=torch.tensor([y])
    out = model(input_ids=data,labels=target,use_cache=False)
    scores=out.logits[0,:-1]
    gold=target[0,1:]
    explicit = F.cross_entropy(scores,gold,ignore_index=-100)
    take = gold != -100
    individual=F.cross_entropy(scores[take],gold[take],reduction='none')
    torch.testing.assert_close(out.loss,explicit)
    torch.testing.assert_close(out.loss,individual.mean())
    return dict(model=MODEL,revision=REVISION, messages=MESSAGES,
                ids=full,labels=y,score_positions=take.nonzero().flatten().tolist(),
                loss=out.loss.item(),individual=individual.tolist())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--local',type=Path)
    a=p.parse_args()
    print(json.dumps(check(*load(a.local)),ensure_ascii=False,indent=2))
