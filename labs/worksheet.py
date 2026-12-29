"""第 6 章编程练习。运行查看已验证的参照。复制文件后填入自己的函数，再执行 --check。"""
import argparse
import math
import torch
from heads import loop


def student_heads(q,k,v,h):
    """接收三个 B×T×D 张量与头数，返回合并后的 B×T×D 张量。"""
    # 依次写出分头、点积与缩放、未来位置遮挡、按行归一化、值向量汇集和合头。
    # 可用 torch 的 reshape、transpose、triu、masked_fill、softmax 和 @。
    raise NotImplementedError('请按第 6.7、6.8 节完成本函数，参考答案在 heads.py。')


def tests(fn):
    t=torch.arange(1,9,dtype=torch.float64).reshape(1,2,4)
    zero=torch.zeros_like(t)
    ref=torch.tensor([[[1.,2.,3.,4.],[3.,4.,5.,6.]]],dtype=t.dtype)
    torch.testing.assert_close(fn(zero,zero,t,2),ref)
    print('已验证分头、合头和均匀因果权重')
    rng=torch.Generator().manual_seed(53)
    for b,t,d,h in [(2,3,8,2),(1,4,9,3),(2,5,48,4)]:
        q,k,v=[torch.randn(b,t,d,dtype=torch.float64,generator=rng) for _ in range(3)]
        got=fn(q,k,v,h)
        assert got.shape==q.shape
        torch.testing.assert_close(got,loop(q,k,v,h),rtol=1e-9,atol=1e-10)
        k[:,-1,:]+=5
        v[:,-1,:]+=7
        torch.testing.assert_close(got[:,:-1],fn(q,k,v,h)[:,:-1],rtol=1e-9,atol=1e-10)
        ref=[a.detach().clone().requires_grad_() for a in (q,k,v)]
        test=[a.detach().clone().requires_grad_() for a in (q,k,v)]
        weight=torch.randn(b,t,d,dtype=q.dtype,generator=rng)
        expected=torch.autograd.grad((loop(*ref,h)*weight).sum(),ref)
        y=fn(*test,h)
        if not y.requires_grad:
            raise AssertionError('输出已脱离计算图，请检查 detach 或无梯度区域')
        actual=torch.autograd.grad((y*weight).sum(),test,allow_unused=True)
        for name,g,r in zip(('q','k','v'),actual,expected):
            if g is None:
                raise AssertionError('未收到梯度的输入为 '+name)
            torch.testing.assert_close(g,r,rtol=1e-8,atol=1e-10)
    print('已验证不同批量、宽度、头数、未来输入和三路梯度')
    return True


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.check:
        tests(student_heads)
    else:
        from heads import many
        print('正在检查随书参考实现。请复制本文件，在副本中完成 student_heads 后加 --check 运行。')
        tests(many)
