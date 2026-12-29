"""第 15 章。小矩阵的图文对比损失与空间信息反例，不调用视觉模型。"""
import math


def tiles(h, w, patch, merge):
    assert min(h, w, patch, merge)>0
    assert h%(patch*merge)==0 and w%(patch*merge)==0
    return (h//(patch*merge))*(w//(patch*merge))


def mean_pool(a):
    return [[sum(a[i+di][j+dj] for di in range(2) for dj in range(2))/4
             for j in range(0, len(a[0]), 2)] for i in range(0,len(a),2)]


def contrastive():
    images = [[1, 0], [0, 1]]
    texts = [[1, 0], [.6, .8]]
    z = [[sum(a*b for a,b in zip(i,t))/.2 for t in texts] for i in images]
    def ce(rows):
        loss = 0.
        for i, row in enumerate(rows):
            m = max(row)
            loss += m + math.log(sum(math.exp(x-m) for x in row)) - row[i]
        return loss / len(rows)
    return ce(z), ce(list(zip(*z)))


def run():
    a = [[int(i==j) for j in range(4)] for i in range(4)]
    b = [[int((i^1)==j) for j in range(4)] for i in range(4)]
    assert a != b and mean_pool(a) == mean_pool(b)
    print('合并前', a, b)
    print('相同的合并结果', mean_pool(a))
    u, v = contrastive()
    print('行与列的平均损失', u, v, '双向平均', (u+v)/2)
    print('图块数与合并后的数量', tiles(512,768,16,1), tiles(512,768,16,2))


if __name__ == '__main__':
    run()
