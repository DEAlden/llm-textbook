"""第 11 章。有限回答集上的奖励、偏好优化和组内比较。"""
from math import exp, log, log1p, sqrt
from gradients import softmax


def relative_entropy(p, q):
    return sum(a * log(a/b) for a, b in zip(p, q) if a > 0)


def optimum(reference, rewards, beta):
    return softmax([log(q) + r/beta for q, r in zip(reference, rewards)])


def objective(p, q, r, beta):
    return sum(a*b for a, b in zip(p, r)) - beta*relative_entropy(p, q)


def dpo_loss(preferred, rejected, ref_good, ref_bad, beta=1):
    d = log(preferred/ref_good) - log(rejected/ref_bad)
    u = -beta*d
    return max(0., u) + log1p(exp(-abs(u)))


def clipped(ratio, advantage, eps=.2):
    bounded = max(1-eps, min(1+eps, ratio))
    return min(ratio*advantage, bounded*advantage)


def relative_advantages(rewards, eps=1e-8):
    ave = sum(rewards)/len(rewards)
    sd = sqrt(sum((r-ave)**2 for r in rewards)/len(rewards))
    return [(r-ave)/(sd+eps) for r in rewards]


def run():
    q, r, beta = [.4, .6], [1., 0.], 1.
    star = optimum(q, r, beta)
    target = objective(star, q, r, beta)
    steps = []
    for k in range(101):
        p = [k/100, 1-k/100]
        val = objective(p, q, r, beta)
        assert abs(target-val-beta*relative_entropy(p, star)) < 1e-12
        steps.append((val, p))
    before = dpo_loss(.3, .2, .3, .2)
    after = dpo_loss(.25, .1, .3, .2)
    assert before > after and abs(after - log(8/5)) < 1e-12
    print('最优策略', star, '百分位网格最优策略', max(steps)[1])
    print('成对损失', before, after)
    print('裁剪目标', [clipped(x, a) for x in [1.5, .6] for a in [2., -2.]])
    print('组内优势', relative_advantages([1, 0, 0, 0]))
    assert relative_advantages([1]*4) == [0]*4
    return star


if __name__ == '__main__':
    run()
