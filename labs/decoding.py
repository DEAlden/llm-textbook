"""第 9 章。在一组固定分数上依次使用温度、核采样和随机抽取。"""
import math
import random
from collections import Counter
from gradients import softmax


def prefix_size(probabilities, threshold):
    total = 0.0
    for i, value in enumerate(probabilities, 1):
        total += value
        if total >= threshold:
            return i
    return len(probabilities)


def nucleus(logits, temperature, threshold):
    if not logits or temperature <= 0 or not (0 < threshold <= 1):
        raise ValueError('需要非空分数、正温度和 (0, 1] 内的阈值')
    base = max(logits)
    p = softmax([(v - base)/temperature for v in logits])
    order = sorted(range(len(p)), key=p.__getitem__, reverse=True)
    k = prefix_size([p[i] for i in order], threshold)
    mass = sum(p[i] for i in order[:k])
    return [x/mass if i in order[:k] else 0.0 for i, x in enumerate(p)]


def run(seed=7, n=5000):
    z = [math.log(x) for x in [.5, .25, .15, .07, .03]]
    p = nucleus(z, 1, .8)
    assert all(abs(a-b) < 1e-12 for a, b in zip(p, [5/9, 5/18, 1/6, 0, 0]))
    q = nucleus(z, .5, .8)
    assert all(abs(a-b) < 1e-12 for a, b in zip(q, [.8, .2, 0, 0, 0]))
    rng = random.Random(seed)
    counts = Counter(rng.choices(range(len(p)), weights=p, k=n))
    assert counts[3]+counts[4] == 0
    print('温度 1', p)
    print('温度 0.5', q)
    print('温度 1 的抽样频率', [counts[i]/n for i in range(len(p))])
    return p, q


if __name__ == '__main__':
    run()
