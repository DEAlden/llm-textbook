"""附录 C。用自动求导检查共享权重与层归一化，用置换检验注意力。"""
import torch
from torch.nn.functional import layer_norm, one_hot
import math


def check():
    torch.manual_seed(7)
    typ=torch.float64
    P=one_hot(torch.tensor([2,0,2]), num_classes=5).to(typ)
    E=torch.randn(5, 4, dtype=typ, requires_grad=True)
    X=P @ E
    X.retain_grad()
    H=X.tanh()
    Z=H @ E.T
    G=torch.randn_like(Z)
    (Z*G).sum().backward()
    formula=P.T @ X.grad + G.T @ H.detach()
    torch.testing.assert_close(E.grad,formula)
    print('共享嵌入两路梯度的最大差值',float((E.grad-formula).abs().max()))
    p=P[:,[2,0,1]]
    perm=torch.eye(3,dtype=typ)[[2,0,1]]
    def attn(a):
        return (a @ a.T/math.sqrt(a.size(1))).softmax(-1) @ a
    torch.testing.assert_close(attn(perm@p),perm@attn(p))
    x=torch.randn(4,6,dtype=typ,requires_grad=True)
    scale=torch.randn(6,dtype=typ)
    u=torch.randn_like(x)
    y=layer_norm(x,(6,),weight=scale,eps=1e-5)
    (y*u).sum().backward()
    with torch.no_grad():
        xc=x-x.mean(-1,keepdim=True)
        r=(xc.square().mean(-1,keepdim=True)+1e-5).sqrt()
        z=xc/r
        g=u*scale
        dx=(g-g.mean(-1,keepdim=True)-z*(g*z).mean(-1,keepdim=True))/r
        torch.testing.assert_close(dx,x.grad)
        print('层归一化的最大梯度差值',float((dx-x.grad).abs().max()))
    return True


if __name__=='__main__':
    check()
