"""第 18 章。复用第 6 章序列，唯一改变为每层注意力的局部窗口。"""
import json
import math
import torch
import torch.nn.functional as F
from tiny import Config, Decoder


def fit(width,seed):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    model=Decoder(Config())
    assert width>0
    for block in model.blocks:
        m=block.attn.future
        # 在原有的未来掩码之外，还排除距当前至少 width 的过去位置。
        m.logical_or_(torch.ones_like(m).tril(-width))
    seq=torch.tensor([[0,4,5,6,7,1],[0,8,9,6,10,1]])
    x,y=seq[:,:-1],seq[:,1:]
    opt=torch.optim.AdamW(model.parameters(),lr=.01,weight_decay=0.)
    for step in range(160):
        opt.zero_grad(set_to_none=True)
        z=model(x)
        F.cross_entropy(z.flatten(0,1),y.flatten()).backward()
        opt.step()
    with torch.no_grad():
        z=model(x)
        loss=F.cross_entropy(z.flatten(0,1),y.flatten()).item()
        p=z[:,3].softmax(-1)[:,10].tolist()
        lower=(4 if width==1 else 2)*math.log(2)/10
        assert loss>=lower-1e-6
        if width==1:
            torch.testing.assert_close(z[0,3],z[1,3])
    return dict(width=width, seed=seed, loss=loss, prob_10=p, lower=lower)


if __name__=='__main__':
    print(json.dumps([fit(w,s)for w in [1,2,32]for s in [7,17,27]],indent=2))
