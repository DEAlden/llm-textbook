# 实验入门与复现方法

## 四种运行方式

第一次接触程序时，可以先下载本书的互动版 `index.html`，用浏览器打开，在第 1 章切换候选集合。要在自己的电脑上运行代码，从 [GitHub 仓库](https://github.com/DEAlden/llm-textbook)下载源代码压缩包并解压。打开终端，进入能看到 `README.md`、`book` 和 `labs` 的目录。下文中的命令均从这个目录运行。

| 层次 | 用到的文件 | 需要的环境 |
|---|---|---|
| 互动阅读 | `docs/index.html` | 浏览器，打开后离线可用 |
| 频数与评测 | `labs/corpus.py`、`labs/project.py` 等 | Python 标准库 |
| 模型训练 | `labs/tiny.py`、`labs/train.py` 等 | Python 与 PyTorch |
| 真实模型 | `labs/real.py`、`labs/lora.py` 等 | 另装 Transformers，并下载指定权重 |

**先运行一个不需要第三方库的程序。** 在 Windows 上可以用 `py`，在 macOS 或 Linux 上一般用 `python3`。若已经进入虚拟环境，统一使用 `python`。以下两行依次显示 Python 版本和第一章的频数表。

```bash
python --version
python labs/corpus.py
```

标准库实验要求 Python 3.10 或更高版本，指定的 PyTorch 要求 Python 3.11 或更高版本。随书示例在 Python 3.12.14 上运行。第二条输出中应找到“全部 96”“两个候选合计 39”。若系统提示找不到文件，先列出当前目录中的文件，检查是否进入了包含 `labs` 的那一层。

**程序与结果。** 代码保存在 `labs`，已有的真实运行记录保存在 `labs/results`。核对结果不需要重新训练大模型。附录后文依次解读列表、矩阵和训练循环。

## 列表、下标与计数

在终端输入 `python` 可进入交互环境，逐行试验下列代码。也可以将代码保存为一个以 `.py` 结尾的文本文件，再从终端运行。方括号表示按次序保存的列表。第一个位置的下标是 0，最后一个位置也可以写成 $-1$。

```python
x = [0, 4, 5, 1]
print(x[0], x[-1])
print(x[:-1])
print(x[1:])
print(list(zip(x[:-1], x[1:])))
```

第一行输出 0 和 1。切片 `x[:-1]` 从开头取到末项之前，结果为 `[0, 4, 5]`。`x[1:]` 从下标 1 取到末尾，结果为 `[4, 5, 1]`。`zip` 将相同位置配成一对，最后得到 `[(0, 4), (4, 5), (5, 1)]`。这就是第 3 章目标左移的最小实现。

**从原始记录得到计数。** 退出交互环境后，回到仓库根目录。若希望自己读取第一章的记录，可把以下几行放到一个新的 Python 文件中运行。第一行导入标准库的计数工具。

```python
from collections import Counter
from pathlib import Path

text = Path('labs/contexts.tsv').read_text(encoding='utf-8')
rows = [s.split('\t') for s in text.splitlines()[1:]]
freq = Counter(r[3] for r in rows if r[2].endswith('的权'))
print(freq['利'], freq['力'], freq['限'])
```

结果为 `20 0 6`。文件第一行是字段名，故用 `[1:]` 跳过。每行的第 3 项保存上文，第 4 项是后继字符。把“的权”换成“家权”再跑一次，预期得到 `0 10 0`。若把条件改成“有权”，三个数字都可能为零，此时应打印全部后继，不能据此判定原表为空。

## 安装环境并做第一次矩阵计算

虚拟环境把本项目安装的库放在单独目录。建议使用 Python 3.12 的 64 位版本。在 macOS 或 Linux 终端逐行运行

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r labs/requirements-torch.txt
```

在 Windows 的命令提示符中，前两行改为 `py -3.12 -m venv .venv` 和 `.venv\Scripts\activate.bat`。也可以跳过激活，直接把命令中的 `python` 换成 `.venv\Scripts\python.exe`。首次安装需要网络。若已有适用的 PyTorch 环境，也可直接测试。

```python
import torch

h = torch.tensor([[2., 1.]])
W = torch.tensor([[1., 0., -1.], [0., 1., 1.]])
z = h @ W
print(h.shape, W.shape, z.shape)
print(z)
print(z.softmax(dim=-1))
```

`torch.tensor` 把数值放入张量。写成 `2.` 是让程序使用浮点数。符号 `@` 表示矩阵乘法。形状应为 $(1,2)$、$(2,3)$ 和 $(1,3)$。输出分数依次为 2、1、$-1$。`dim=-1` 指沿最后一维归一化，概率约为 0.7054、0.2595、0.0351。

若误写成 `dim=0`，这份输入的每列只有一个数，归一化后得到三个 1。每行概率之和不再是 1。第 5 章将同样的检查用到了三行注意力矩阵上。

## 自动求导与更新

接续上一节的 $h$ 和 $W$。把矩阵标记为需要梯度，再重新执行前向计算。PyTorch 根据参与运算的张量构建计算图。对标量损失调用 `backward`，程序就会沿图反向累计梯度。

```python
from torch.nn import functional as F

W.requires_grad_(True)
target = torch.tensor([0])
loss = F.cross_entropy(h @ W, target)
loss.backward()
print(loss.item())
print(W.grad)

with torch.no_grad():
    W -= 0.1 * W.grad
W.grad = None
print(F.cross_entropy(h @ W, target).item())
```

类别 0 对应第 3 章例题中的第一项“力”。损失约为 0.3490，更新后约为 0.2784。`F.cross_entropy` 的输入是分数，函数内部已经包含对数归一化。若先做一次 softmax，程序会把概率又当作分数处理。

`torch.no_grad()` 让更新操作不进入下一轮求导图。把 `W.grad` 设为空，是为了使下一轮只累积新的梯度。若有意进行梯度累积，应等一个完整的更新区间结束后再清空。

### 第一次运行小模型

运行 `python labs/attention.py`，第三行输出应接近 $(1.51054,0.66952)$。再运行 `python labs/tiny.py`，先看参数量是否为 51 168，再看输出形状与最后的两条序列。对损失曲线的比较应优先核对数据、参数初始化和版本。最后几位浮点数可能因设备或运算顺序而变化。

## 怎样读训练脚本

打开 `labs/train.py`，先沿着一条记录看五个函数。`data` 先分组，再从训练数据建立词表。`blocks` 把每条记录变成输入和目标。`objective` 对有效位置的损失求和。`measure` 在不更新参数的前提下汇总结果。`fit` 负责按轮抽取小批量并更新参数。

```bash
python labs/train.py --seeds 7 --epochs 1
python labs/train.py
python labs/train.py --diagnostics
```

第一次只跑一个种子和一轮，用于核对子集数量。训练块为 418 个，验证块为 96 个。完整命令按随机种子 7、17、27 各跑 12 轮，输出 JSON 数组。每条 `history` 记录依次保存训练轮次、训练平均损失和验证平均损失。第三个命令比较相同验证位置在第 7、12 轮的损失差。

### 常见故障的定位次序

| 现象 | 优先检查 | 直接验证 |
|---|---|---|
| 无法导入库 | 运行与安装是否使用同一环境 | 输出 `sys.executable`，用同一解释器安装 |
| 损失出现非数值 | 掩码是否整行为空、分母是否为零 | 打印有效位置数和有限性检查 |
| 每次训练结果完全一样 | 种子是否在初始化之前设置 | 比较初始权重的一小段 |
| 训练损失低到违背下界 | 监督位置、可见范围、平均单位 | 改动未来输入，比较早期分数 |

在读完本节后，可以独立改变一个量。例如，将小批量从 16 改成 8。若轮数固定，每轮更新次数也会变化。为了区分批量与更新次数的影响，可以分别固定处理词元数和更新步数做两次对照，并写出各自实际使用的数据量。

## 真实模型如何复现

真实模型实验固定为 [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775)。随书记录使用 Python 3.12.14、PyTorch 2.16.0、Transformers 4.57.6，运行在 macOS 的 Arm 处理器上。权重文件约 0.99 GB，本地计算使用 32 位浮点数，还需为模型和中间结果留出内存。

```bash
python -m pip install -r labs/requirements-model.txt
python labs/real.py --tokens
python labs/real.py
python labs/lora.py --objective full
python labs/lora.py --objective pair
```

首次运行时程序会下载所需的公开文件。若已准备好本地模型目录，给每条模型命令加 `--local 路径`，目录内应含配置、词表和 `model.safetensors`。所有实验只在本地计算，脚本将结果写到终端。要保留新运行，请另选文件名，不要覆盖随书记录。

### 如何选择下一步

要检查示例顺序，运行 `python labs/context.py`。要检查键值缓存，运行 `python labs/inference.py --inspect`。对日期项目，`grounded.py` 和 `transfer.py` 默认只回放离线数据，带 `--generate` 才运行模型。`choose.py` 对两个候选重新评分。

若设备不便加载权重，先运行 `python labs/project.py`，再打开 `labs/results/choose.json`。找出最后一题的 `scores`，自己用第 20 章公式计算两项的相对概率。这样可以检查从分数到答案的过程。要验证模型本身是否产生了这些分数，则要加载相同权重和分词器重新前向计算。

各实验的输入、命令与预期观察集中在[实验目录](https://github.com/DEAlden/llm-textbook/tree/main/labs)。模型权重和第三方库由各自的发布方提供。

## 函数、切片与分头

第 6 章的模型使用了函数、对象和张量维度。先看如何把一段固定操作改成可以多次调用的函数。下例从一行数中选出第 `i` 个头，约定每头长度相同，下标从 0 开始。

```python
def select_head(row, i, width):
    left = i * width
    return row[left:left + width]

rows = [[1, 2, 3, 4], [5, 6, 7, 8]]
answers = []
for row in rows:
    answers.append(select_head(row, 0, 2))
print(answers)
```

`def` 后面是函数名和参数。缩进相同的语句属于同一层，`return` 将结果交还调用位置。`for` 会把每一行依次放进变量 `row`。`append` 在已有列表的末尾添加一项。最后得到 `[[1,2],[5,6]]`。若把头的下标从 0 改为 1，得到 `[[3,4],[7,8]]`。

对二维张量，`x[:, 0:2]` 表示保留所有行，取第 0、1 列。冒号左端包含在内，右端不包含在内。`x[:, 2:4]` 取余下两列。利用 `torch.cat([a, b], dim=-1)` 沿已有的最后一维连接两个结果，应能恢复原数组。若用 `torch.stack`，则会新建一维，形状与内容的解释都不同。

第 6.6 节的 `chunk(3, dim=-1)` 沿最后一维将三份同宽投影分开。`map(split, parts)` 则将同一个 `split` 函数依次作用到每份投影。初学时可将它改写为三个单独的函数调用，再到第 6.7 节检验各个位置的编号。

**自检。** 输入宽度 6、每个头宽度 2 时，合法头下标为 0、1、2。若给出 3，普通列表切片可能只返回空列表。计算前检查宽度是否为头数的整数倍、索引是否在界内，有助于在真正出错的位置得到提示。

## 从参数矩阵到模型对象

当网络只有一个参数矩阵时，直接调用矩阵乘法即可。如果包含许多层，优化器怎样知道要更新哪些对象？PyTorch 的 `nn.Module` 负责组织子层和参数。下面的类只实现一层线性变换，输入有两个坐标，输出有三个坐标。

```python
import torch
from torch import nn

class Projection(nn.Module):
    def __init__(self):
        super().__init__()
        self.layer = nn.Linear(2, 3, bias=False)

    def forward(self, x):
        return self.layer(x)

proj = Projection()
print([(n, list(p.shape)) for n, p in proj.named_parameters()])
print(proj(torch.tensor([[2., 1.]])).shape)
```

`class` 定义一种对象。`Projection()` 创建一个实例，初始化函数 `__init__` 先完成父类的设置，再把线性层登记为这个实例的子层。`self` 指向当前实例。执行 `proj(x)` 时，框架会调用它的 `forward` 方法。

第一个输出只有 `layer.weight`，形状为 `[3, 2]`。PyTorch 的线性层将输出维放在前面，内部计算相当于 `x @ weight.T`。正文把右乘矩阵写成 $2\times3$，两种存放方式给出相同的线性变换。第二个输出形状为 `[1, 3]`。

普通张量赋给成员变量时不会自动成为可训练参数。用 `nn.Parameter` 可以显式注册一个待学习的张量，用 `register_buffer` 可以登记一个随模型移动、但不交给优化器的状态，例如因果掩码。多个子层可放入 `nn.ModuleList` 或 `nn.Sequential`。若只装在普通列表里，递归枚举参数时可能找不到它们。

**自检。** 将偏置打开，重新打印参数清单，应增加长度为 3 的向量。若参数量依然为 6，应检查是否重新创建了对象，或打印的是旧实例。
