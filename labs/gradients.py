"""第 2、3 章。只依赖 Python 标准库，所有矩阵均按行存储。"""
import math
import json

H = [2., 1.]
W = [[1., 0., -1.], [0., 1., 1.]]


def softmax(scores):
    m = max(scores)
    weights = [math.exp(s - m) for s in scores]
    total = sum(weights)
    return [w / total for w in weights]


def project(h, w):
    return [sum(a*b for a, b in zip(h, col)) for col in zip(*w)]


def loss(w):
    return -math.log(softmax(project(H, w))[0])


def gradient(w):
    g = softmax(project(H, w))
    g[0] -= 1
    return [[a*b for b in g] for a in H]


def perturb(w, i, j, delta):
    changed = [row[:] for row in w]
    changed[i][j] += delta
    return loss(changed)


def finite_difference(w, i, j, eps):
    return (perturb(w, i, j, eps) - perturb(w, i, j, -eps)) / (2 * eps)


def run():
    g = gradient(W)
    errors = {}
    for power in range(1, 14):
        step = 10.**(-power)
        errors[power] = max(abs(g[i][j] - finite_difference(W, i, j, step))
                            for i in range(2) for j in range(3))
    new = [[a - .1*b for a, b in zip(row, rowgrad)] for row, rowgrad in zip(W, g)]
    assert errors[5] < 1e-9
    assert all(abs(sum(row)) < 1e-12 for row in g)
    assert abs(loss(new) - .2784471627) < 1e-9
    return dict(p=softmax(project(H, W)), gradient=g, new=new, loss=loss(W),
                new_loss=loss(new), errors=errors)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
