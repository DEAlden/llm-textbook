"""第 18 章。比较专家参数、局部窗口和有限维线性注意力。"""
from math import isclose


def attend(q, keys, values):
    numer = [0.]*len(values[0])
    denom = 0.
    for k, v in zip(keys, values, strict=True):
        s = sum(a*b for a,b in zip(q,k,strict=True))
        denom += s
        numer = [a+s*b for a,b in zip(numer,v)]
    return [n/denom for n in numer]


def recurrent(queries, keys, values):
    # 输入已经过正特征映射，演示的是归一化线性核，不含 softmax。
    m, d = len(keys[0]), len(values[0])
    state = [[0.]*d for _ in range(m)]
    sums = [0.]*m
    outputs = []
    for q,k,v in zip(queries,keys,values,strict=True):
        for i in range(m):
            sums[i] += k[i]
            for j in range(d):
                state[i][j] += k[i]*v[j]
        z = sum(a*b for a,b in zip(q,sums))
        if z<=0:
            raise ValueError('该示例要求正的归一化分母')
        outputs.append([sum(q[i]*state[i][j] for i in range(m))/z for j in range(d)])
    return outputs


def run():
    qs = [[1.,1.],[1.,2.],[2.,1.]]
    ks = [[2.,1.],[1.,1.],[1.,2.]]
    vs = [[1.,0.],[0.,1.],[1.,1.]]
    explicit = [attend(q,ks[:i+1],vs[:i+1]) for i,q in enumerate(qs)]
    out = recurrent(qs,ks,vs)
    assert all(isclose(u,v) for a,b in zip(out,explicit) for u,v in zip(a,b))
    print('三步的归一化核注意力',out)
    routed = [8,8,4,4,8,0,0,0]
    assert sum(routed)==32
    print('每个专家平均接收',sum(routed)/len(routed),'次分配，峰值',max(routed))
    return out


if __name__ == '__main__':
    run()
