"""第 18.4 节变式。把有区分力的输入向前移动一格，检查信息在哪一层到达。"""
import torch
import torch.nn.functional as F
import json
from tiny import Config, Decoder


def experiment(layers,seed,second=None,trace=None):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    model=Decoder(Config(layers=layers))
    for block in model.blocks:
        m=block.attn.future
        m.logical_or_(torch.ones_like(m).tril(-2))
    if second is None:
        second = [0,8,5,6,10,1]
    if len(second)!=6 or second[3]!=6:
        raise ValueError('请保持两个序列等长，并在位置 3 使用编号 6')
    ids=torch.tensor([[0,4,5,6,7,1],second])
    x,y=ids[:,:-1],ids[:,1:]
    opt=torch.optim.AdamW(model.parameters(),lr=.01,weight_decay=0.)
    for step in range(160):
        opt.zero_grad(set_to_none=True)
        z=model(x)
        if trace is not None:
            p=z[:,3].detach().softmax(-1)[:,10].tolist()
            trace.append((step,*p))
        F.cross_entropy(z.flatten(0,1),y.flatten()).backward()
        opt.step()
    with torch.no_grad():
        z=model(x)
        loss=F.cross_entropy(z.flatten(0,1),y.flatten()).item()
        h=model.token(x)+model.position(torch.arange(5))
        if trace is not None:
            trace.append((160,*z[:,3].softmax(-1)[:,10].tolist()))
        diff=[]
        for block in model.blocks:
            h=block(h)
            diff.append((h[0,3]-h[1,3]).abs().max().item())
            start=max(0,3-len(diff))
            if torch.equal(x[0,start:4],x[1,start:4]):
                assert diff[-1]<1e-10, '当前层尚看不到分歧，请核对掩码'
    return dict(layers=layers,seed=seed,loss=loss,max_abs_at_six=diff)


if __name__=='__main__':
    print(json.dumps([experiment(n,s) for n in (1,2) for s in (7,17,27)],indent=2))
