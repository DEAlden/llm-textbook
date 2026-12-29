"""第 6 章。逐头循环与并行实现的独立核对，使用有序编号暴露维度错误。"""
import torch
from torch import nn
from attention import causal_attention
from tiny import Attention, Config


def split_heads(x, heads):
    batch, steps, width = x.shape
    if width % heads:
        raise ValueError('特征宽度须为头数的整数倍')
    return x.reshape(batch, steps, heads, width//heads).transpose(1,2)


def join_heads(x):
    batch, heads, steps, width = x.shape
    return x.transpose(1,2).reshape(batch, steps, heads*width)


def loop(q, k, v, heads):
    """逐条序列、逐个头调用二维的 causal_attention。"""
    B,T,D=q.shape
    assert D%heads==0
    buffers = []
    for batch in range(B):
        parts = []
        for i in range(heads):
            a,b=i*(D//heads),(i+1)*(D//heads)
            part,_=causal_attention(q[batch,:,a:b], k[batch,:,a:b], v[batch,:,a:b])
            parts.append(part)
        buffers.append(torch.cat(parts,dim=-1))
    return torch.stack(buffers)


def many(q, k, v, heads):
    qs,ks,vs=[split_heads(x,heads) for x in (q,k,v)]
    t=qs.shape[-2]
    mask=torch.ones(t,t,dtype=torch.bool,device=q.device).triu(1)
    s=(qs@ks.transpose(-2,-1))/(qs.size(-1)**.5)
    weights=s.masked_fill(mask,-torch.inf).softmax(-1)
    return join_heads(weights@vs)


def check():
    torch.manual_seed(7)
    torch.set_num_threads(1)
    x=torch.arange(1,9).reshape(1,2,4)
    split=split_heads(x,2)
    wrong=x.reshape(1,2,2,2)
    assert split.shape==wrong.shape
    assert split[0,0,1].tolist()==[5,6] and wrong[0,0,1].tolist()==[3,4]
    torch.testing.assert_close(join_heads(split),x)
    print('第一头的正确与错误分组',split[0,0].tolist(),wrong[0,0].tolist())
    q=k=torch.zeros_like(x,dtype=torch.float64)
    m=many(q,k,x.double(),2)
    assert m.tolist()==[[[1.,2.,3.,4.],[3.,4.,5.,6.]]]
    print('均匀注意力合并后',m.tolist())
    block=Attention(Config()).double()
    x=torch.randn(2,5,48,dtype=torch.float64)
    q,k,v=block.qkv(x).chunk(3,dim=-1)
    a=block.out(loop(q,k,v,4))
    b=block.out(many(q,k,v,4))
    c=block(x)
    torch.testing.assert_close(a,b,rtol=1e-10,atol=1e-12)
    torch.testing.assert_close(a,c,rtol=1e-10,atol=1e-12)
    print('循环与并行实现的最大差值',float((a-b).detach().abs().max()))
    z=x.clone()
    z[:,3:]+=4
    torch.testing.assert_close(block(z)[:,:3],c[:,:3])
    assert not torch.allclose(block(z)[:,3:],c[:,3:])
    # 把共同输出层也纳入求导，用一次更新核对参与训练的参数。
    target=torch.zeros_like(c)
    cost=nn.functional.mse_loss(c,target)
    opt=torch.optim.SGD(block.parameters(),lr=.05)
    opt.zero_grad(set_to_none=True)
    cost.backward()
    assert block.out.weight.grad.norm().item()>0
    opt.step()
    after=nn.functional.mse_loss(block(x),target)
    assert after<cost
    print('训练一步的平方损失',cost.item(),after.item())
    return True


if __name__=='__main__':
    check()
