"""第 5 章。让输入同时进入三条投影，改变标量目标以检查未来位置的梯度。"""
import math
import torch
from attention import causal_attention


def check():
    typ = torch.float64
    v = math.sqrt(2)
    wq,wk,wv = [torch.tensor(m,dtype=typ) for m in (
        [[v,0],[0,v],[v,0]], [[1,0],[0,1],[-1,0]], [[2,0],[0,2],[2,2]])]
    x = torch.eye(3,dtype=typ,requires_grad=True)
    def objective(h):
        out,a = causal_attention(h@wq,h@wk,h@wv)
        return out[1,0]
    loss=objective(x)
    loss.backward()
    with torch.no_grad():
        a = 1/(1+math.e)
        d = 2*a*(1-a)
        ds=torch.zeros_like(x)
        ds[1,0]=d
        ds[1,1]=-d
        dq = (ds @ wk / v) @ wq.T
        dk = (ds.T @ wq / v) @ wk.T
        dv = torch.tensor([[a,0],[1-a,0],[0,0]],dtype=typ) @ wv.T
        torch.testing.assert_close(x.grad, dq+dk+dv, atol=1e-12,rtol=1e-12)
        assert x.grad[2].abs().max().item() == 0
        bump=torch.zeros_like(x)
        bump[1,1]=1e-5
        diff = (objective(x+bump)-objective(x-bump))/(2e-5)
        torch.testing.assert_close(diff,x.grad[1,1],atol=1e-9, rtol=1e-9)
        print('分路径', [m[1,1].item()for m in (dq,dk,dv)])
        print('合计、数值差分',x.grad[1,1].item(),diff.item())
        print('最大绝对差',(x.grad-dq-dk-dv).abs().max().item())
        print('输入梯度',x.grad)
        return x.grad


if __name__=='__main__':
    check()
