"""第 5 章。可见位置、前缀不变性与注意力的反向传播。"""
import math
import torch


def causal_attention(q, k, v):
    scores = (q @ k.T) / math.sqrt(q.size(-1))
    future = torch.ones_like(scores, dtype=torch.bool).triu(1)
    weights = scores.masked_fill(future, -torch.inf).softmax(-1)
    return weights @ v, weights


def wrong_order(q, k, v):
    return ((q @ k.T) / math.sqrt(q.size(-1))).softmax(-1).tril() @ v


def check():
    r = math.sqrt(2)
    q, k, v = [torch.tensor(m, dtype=torch.float64, requires_grad=True) for m in (
        [[r, 0], [0, r], [r, 0]], [[1, 0], [0, 1], [-1, 0]],
        [[2, 0], [0, 2], [2, 2]])]
    out, a = causal_attention(q, k, v)
    assert torch.count_nonzero(a.triu(1)) == 0
    torch.testing.assert_close(a.sum(-1), torch.ones_like(a[:, 0]))
    changed_k, changed_v = k.detach().clone(), v.detach().clone()
    changed_k[2, 0] = 1
    changed_v[2] += 20
    other, _ = causal_attention(q, changed_k, changed_v)
    torch.testing.assert_close(out[:2], other[:2])
    assert not torch.allclose(out[2], other[2])
    bad = wrong_order(q, k, v)
    bad2 = wrong_order(q, changed_k, changed_v)
    assert not torch.allclose(bad[0], bad2[0])
    # 目标是第 3 行的第 1 个分量。矩阵只在这个位置接收 1。
    u = torch.zeros_like(out)
    u[2, 0] = 1
    with torch.no_grad():
        da = u @ v.T
        ds = a * (da - (a * da).sum(-1, keepdim=True))
        dq = ds @ k / r
        dk = ds.T @ q / r
        dv = a.T @ u
    out[2, 0].backward()
    for x, ref in zip((q, k, v), (dq, dk, dv)):
        torch.testing.assert_close(x.grad, ref, atol=1e-12, rtol=1e-12)
    print('权重\n', a.detach())
    print('输出\n', out.detach())
    print('分数梯度\n', ds)
    print('顺序错误时的第一项', bad[0, 0].item(), bad2[0, 0].item())
    return out.detach(), ds


if __name__ == '__main__':
    torch.set_printoptions(precision=8)
    check()
