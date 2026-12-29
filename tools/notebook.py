"""生成单文件入门练习。使用 --execute 将 CPU 实测值保存在输出单元。"""
from pathlib import Path
import argparse
import json
import nbformat as nb

ROOT=Path(__file__).resolve().parents[1]
LABS=ROOT/'labs'
cells=[]


def add(kind,source):
    ident='step-'+str(len(cells)+1).zfill(2)
    cells.append(kind(source.strip(),id=ident))


def m(s):add(nb.v4.new_markdown_cell,s)
def c(s):add(nb.v4.new_code_cell,s)


m("""
# 从一次预测到一个可训练的 Transformer

配合《大语言模型　原理、推导与实践》第 1 至 6 章和第 18 章。按顺序运行各单元即可，代码和数据都保存在本页。前两节只需 Python，后面的单元使用 PyTorch，在 CPU 上运行。已保存一次实际运行的结果。

每节先预测现象，再运行程序。修改条件后请从相应的定义单元重新运行，以免沿用旧参数。

[教材主页](https://github.com/DEAlden/llm-textbook)　[完整数据和实验说明](https://github.com/DEAlden/llm-textbook/tree/main/labs)
""")
m("""
## 1　改变分母

下面的 96 条记录来自 2018 年修正《中华人民共和国宪法》第 1 至 143 条正文，忽略标题、条号与空白，保留标点。取每个有后继的“权”及最多七个更早的字符，再取下一个字符。为节省屏幕空间，第一个单元只内嵌最后两个字和后继。完整条号与位置在随书 `contexts.tsv` 中。

先写出“只知道权”和“已经限定为利或力”两种情形下，估计“利”时的分子和分母。
""".replace('`', chr(96)))
rows=(LABS/'contexts.tsv').read_text(encoding='utf-8').splitlines()[1:]
pairs=[r.split('\t')[2][-2:]+r.split('\t')[3] for r in rows]
assert all(len(s)==3 for s in pairs)
c("""from collections import Counter
data = '''
"""+'\n'.join(' '.join(pairs[i:i+8]) for i in range(0,96,8))+"""
'''.split()
assert len(data) == 96
counts = Counter(x[-1] for x in data)
print(counts.most_common(6))
print('全部后继中', counts['利'] / len(data))
print('两个候选中', counts['利'] / (counts['利'] + counts['力']))""")
m("""
**改一处条件。** 把下一格中的“的权”分别改成“家权”和“有权”。若某次的两个候选都没有出现，为什么不能把比例返回成零？
""")
c("""suffix = '的权'
local = Counter(x[-1] for x in data if x[:-1] == suffix)
n = local['利'] + local['力']
print(dict(local))
print(local['利'] / n if n else '分母为零，需要换用短上文或平滑')""")
m("""
## 2　从分数得到梯度

上文向量是 (2, 1)，候选顺序为“力、利、限”。真实答案是第一项。复算第 3 章的例 3.1。若预测概率已经集中在正确项上，梯度还会不会非零？
""")
c("""import math
h = [2., 1.]
matrix = [[1., 0., -1.], [0., 1., 1.]]

def probabilities(w):
    z = [sum(x*y for x,y in zip(h,col)) for col in zip(*w)]
    e = [math.exp(v-max(z)) for v in z]
    return [v/sum(e) for v in e]

p = probabilities(matrix)
g = [p[0]-1, p[1], p[2]]
grad = [[u*gj for gj in g] for u in h]
print('概率', p)
print('分数梯度', g)
print('矩阵梯度', grad)
assert abs(sum(g)) < 1e-12""")
m("""
改动学习率之前，用纸笔计算第 1 行第 1 列的增量。注意矩阵更新取梯度的反方向。
""")
c("""rate = .1
updated = [[w-rate*dw for w,dw in zip(row,drow)]
           for row,drow in zip(matrix,grad)]
print('初始损失', -math.log(p[0]))
print('更新后损失', -math.log(probabilities(updated)[0]))""")
m("""
## 3　自动求导能否恢复纸上的结果

运行这格前需要安装 PyTorch。下面把输入、权重和标签都变为张量，使用 64 位浮点数检查导数。把单行输入复制成两行，分别使用平均损失和总损失，预测参数梯度将怎样变化。
""")
c("""import torch
from torch import nn
import torch.nn.functional as F
torch.set_num_threads(1)
print(torch.__version__)
X = torch.tensor([h], dtype=torch.float64)
W = torch.tensor(matrix, dtype=torch.float64, requires_grad=True)
for n, reduction in [(1,'mean'), (2,'mean'), (2,'sum')]:
    truth = torch.zeros(n, dtype=torch.long)
    loss = F.cross_entropy(X.repeat(n,1) @ W, truth, reduction=reduction)
    dW, = torch.autograd.grad(loss, W)
    print(n, reduction, dW[0,0].item())
    ref = torch.tensor(grad, dtype=W.dtype) * (n if reduction=='sum' else 1)
    torch.testing.assert_close(dW, ref)""")
m("""
## 4　先写一个头

目标取第二行的第一个坐标。哪一行输入的梯度必须全为零？保持其他值不变，改动第三行的键，再看前两行结果。
""")
c("""def head(q,k,v):
    score = q @ k.T / math.sqrt(q.size(1))
    mask = torch.ones_like(score,dtype=torch.bool).triu(1)
    a = score.masked_fill(mask, -torch.inf).softmax(-1)
    return a @ v, a

r = math.sqrt(2)
Q, K, V = [torch.tensor(t, dtype=torch.float64) for t in (
    [[r,0],[0,r],[r,0]], [[1,0],[0,1],[-1,0]], [[2,0],[0,2],[2,2]])]
I = torch.eye(3, dtype=torch.float64, requires_grad=True)
out, a = head(I@Q,I@K,I@V)
out[1,0].backward()
print(a.detach())
print('输出',out.detach())
print('输入梯度',I.grad)
assert I.grad[2].abs().max().item()==0""")
m("""
**反例。** 下面两种方法都能使右上角的权重归零。用未来位置的替换检测哪种方法真正阻断了未来信息。第二次计算若让分母含有未来分数，第一项就会变化。
""")
c("""def after_softmax(q,k,v):
    return ((q@k.T)/math.sqrt(q.size(1))).softmax(-1).tril() @ v

K2 = K.clone()
K2[2,0] = 1.
normal = [head(Q,key,V)[0][0,0].item() for key in (K,K2)]
late = [after_softmax(Q,key,V)[0,0].item() for key in (K,K2)]
print('先屏蔽', normal, '后清零',late)
assert normal[0] == normal[1] and late[0] != late[1]""")
m("""
## 5　从单头到多头

下标次序为批量、位置、特征。先把四个坐标分成两个头，每个头宽度为 2。动手前写出第一个头在第二个位置应该拿到哪两个数。
""")
c("""x = torch.arange(1,9).reshape(1,2,4)
wrong = x.reshape(1,2,2,2)
right = wrong.transpose(1,2)
print('形状是否一致', wrong.shape == right.shape)
print('内容', wrong[0,0].tolist(),right[0,0].tolist())
restored = right.transpose(1,2).reshape(1,2,4)
torch.testing.assert_close(restored,x)""")
m("""
**先试写，再看参照。** 给定 B、T、D 三维输入，写出线性投影、分头、遮挡、合头和输出投影。参考实现中的键转置只交换最后两个维度。注意力函数和模型类直接取自随书 `tiny.py`。
""".replace('`',chr(96)))
tiny=(LABS/'tiny.py').read_text(encoding='utf-8')
c(tiny[tiny.index('from dataclasses'):tiny.index('class Block')])
m("""
## 6　组装模型

归一化后的注意力和前馈网络分别经过一次残差相加。逐项核对可训练参数与模型的计算公式。
""")
c(tiny[tiny.index('class Block'):tiny.index('def demo(')])
m("""
**在训练前提出可以推翻的判断。** 两行都有五个计分位置。第一个输入相同而目标不同，因此平均损失至少为 2 ln 2 / 10。若每步只读自己，编号 6 后还有一次冲突，下界提高为 4 ln 2 / 10。把窗口从 1 改成 2，哪一个冲突能够解除？
""")
window=(LABS/'window.py').read_text(encoding='utf-8')
c(window[window.index('def fit('):window.index("if __name__")])
c("""print('参数数目',params(Config()))
for width in [1,2,32]:
    result=fit(width,7)
    print('窗口',width,'下界',round(result['lower'],6),
          '末次损失',round(result['loss'],6))
    print('在编号 6 后预测 10 的概率',result['prob_10'])""")
m("""
## 7　迁移检验

把第二行从 (0, 8, 9, 6, 10, 1) 改成 (0, 8, 5, 6, 10, 1)。有区别的词元与需要作出不同预测的位置相距两格。若窗口宽度为 2，一层能看到几个位置？两层呢？计算下界后，运行下列单元。不要把存在依赖路径等同于已经学会使用它。
""")
depth=(LABS/'depth.py').read_text(encoding='utf-8')
c(depth[depth.index('def experiment('):depth.index("if __name__")])
c("""second = [0,8,5,6,10,1]
for layers in [1,2]:
    for seed in (7,17,27):
        trace = []
        r=experiment(layers,seed,second=second,trace=trace)
        print(layers,seed,round(r['loss'],6),r['max_abs_at_six'])
        if seed == 7:
            for count,a,b in trace[::40]:
                print('更新步数与两行分给 10 的概率',count,round(a,4),round(b,4))""")
m("""
第一层在编号 6 处的表示相同，第二层才有机会不同。若只看输出损失，容易错过这个结构上的限制。将上格 second 改成 (0, 8, 9, 6, 10, 1)，重新计算最少层数。逐步查看 trace，找出第一行给 10 的概率低于 0.1、第二行高于 0.9 的首次更新步数。若 160 步内从未达到，就记录未达到。

**实验记录建议。** 保留你的预测、改变的一个变量、完整设置、一个与预期相反的现象和用来判断其原因的最小检查。第 8 章把这个方法用在跨年度前的文本训练，第 16 章进一步说明怎样按独立来源评价。

DEAlden，2026 年版。正文 CC BY 4.0，代码 MIT。数据来源见[原文](https://www.gov.cn/guoqing/2018-03/22/content_5276318.htm)。
""".replace('跨年度前的文本训练','条文语料的训练'))
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--execute', action='store_true')
    args=cli.parse_args()
    notebook=nb.v4.new_notebook(cells=cells)
    notebook.metadata['kernelspec']={'display_name':'Python 3','language':'python','name':'python3'}
    if args.execute:
        from nbclient import NotebookClient
        client=NotebookClient(notebook,timeout=120,kernel_name='python3',record_timing=False)
        client.execute()
    for cell in cells:
        cell.metadata={}
    nb.validate(notebook)
    nb.write(notebook, LABS/'first-lab.ipynb')
    print(len(cells),'cells')
