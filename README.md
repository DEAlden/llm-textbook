# 大语言模型　原理、推导与实践

<img src="assets/book-cover.png" width="238" align="right" alt="大语言模型，原理、推导与实践，2026 年版封面">

一本面向初学者的中文开源教材。从入门到精通，读者将手算一次预测，训练一个小型 Transformer，核验真实模型的行为，最后独立完成一个能追溯来源的问答系统。

[**在线阅读**](https://dealden.github.io/llm-textbook/)　[**下载 PDF**](https://github.com/DEAlden/llm-textbook/raw/main/docs/llm-textbook.pdf)　[**离线互动版**](https://github.com/DEAlden/llm-textbook/raw/main/docs/index.html)　[**下载全部源码**](https://github.com/DEAlden/llm-textbook/archive/refs/heads/main.zip)

**2026 年版**　20 章，6 个附录。正文含 100 道习题与逐题解答。互动版另有 20 道反馈题和 32 个可以改变条件的实验。技术年表从早期的语言统计延伸到 2026 年 12 月，资料核对至 12 月 29 日。

第一次读，建议从[第一章](book/01.md)开始。需要补数学时查[附录 A](book/math.md)，不会编程时先读[附录 B](book/python.md)。阅读器可以离线打开，支持搜索、图示放大和收起推导。

<br clear="right">

## 先做一道题

“人民行使国家权”接“利”还是“力”？把同一段文字输入一个真实模型，截在“国家”处与截在“国家权”处，比较两种写法，答案的排序会发生变化。第 1 章用 96 个有出处的记录建立条件概率，第 2 章从实际编号解释切分边界，第 10 章再看边界错误怎样影响训练。

<p align="center"><img src="assets/figures/01-2.svg" width="740" alt="全部后继与限定候选集合时的频数及归一化概率"></p>

## 正文

| 第一篇　语言怎样成为预测问题 | 第二篇　从注意力到预训练 |
|---|---|
| [01　语言模型的基本问题](book/01.md) | [05　自注意力机制](book/05.md) |
| [02　词元、向量与概率分布](book/02.md) | [06　构造一个 Transformer 语言模型](book/06.md) |
| [03　模型如何从误差中学习](book/03.md) | [07　预训练与任务迁移](book/07.md) |
| [04　上文的表示与序列建模](book/04.md) | [08　预训练数据与计算预算](book/08.md) |

| 第三篇　模型怎样学习回答 | 第四篇　用证据完成任务 |
|---|---|
| [09　从条件概率到文本生成](book/09.md) | [13　检索增强生成](book/13.md) |
| [10　指令微调与低秩适配](book/10.md) | [14　工具调用与智能体](book/14.md) |
| [11　偏好学习与强化学习](book/11.md) | [15　图像、语音与多模态语言模型](book/15.md) |
| [12　推理、验证与知识蒸馏](book/12.md) | [16　评测、误差与不确定性](book/16.md) |

| 第五篇　从模型到可靠的系统 | 随章可以核对的材料 |
|---|---|
| [17　推理速度与内存占用](book/17.md) | [真实键值张量的形状与计算误差](labs/results/cache.json) |
| [18　稀疏计算与长上下文](book/18.md) | [递推与显式计算的对照程序](labs/architecture.py) |
| [19　读懂 2026 年的模型与评测](book/19.md) | [两个固定版本的参数和文件清单统计](labs/results/cards.json) |
| [20　综合实践　构建可复查的日期问答系统](book/20.md) | [实验约定与迁移检查](labs/project.md) |

[阅读指南](book/guide.md)　[数学预备知识](book/math.md)　[实验入门](book/python.md)　[进阶推导](book/proofs.md)　[技术年表](book/history.md)　[术语与公式索引](book/glossary.md)　[主要论文与技术报告](book/references.md)

## 在普通电脑上运行

[打开逐格实验笔记](labs/first-lab.ipynb)。笔记内嵌数据和小模型代码，可单独下载。14 个代码单元均已执行，其中 10 个保存了运行输出，从条件概率、手算梯度一直到双层模型的训练。

下载源码，解压后进入仓库根目录。以下命令只需 Python 3.10 或更高版本。若系统使用 `python3` 或 `py` 启动 Python，请替换命令中的 `python`。

```bash
python labs/corpus.py
python labs/gradients.py
python labs/project.py
python labs/project.py "2026年研考初试首日"
```

安装 PyTorch 后可以训练随书的小模型。各轮的训练与验证损失见[训练记录](labs/results/train.json)。第 8 章把模型和二元统计方法放在完全相同的验证位置上比较。

<p align="center"><img src="assets/figures/08-3.svg" width="740" alt="字符语言模型的训练与验证曲线"></p>

```bash
python -m pip install -r labs/requirements-torch.txt
python labs/attention.py
python labs/tiny.py
python labs/train.py
python -m unittest discover -s tests -v
```

[完整实验说明](labs/README.md)包含每个示例的输入、依赖、预期结果和原始记录。真实模型演示可在本地加载 Qwen2.5-0.5B-Instruct。安装包和模型权重首次下载需要网络。

## 阅读、教学与参与

- [课程安排与评分建议](TEACHING.md)提供一学期的教学计划、课堂实验和结课项目。
- [教材比较笔记](reviews/reading.md)、[评审方法](reviews/protocol.md)与[两轮评审和修订记录](reviews/README.md)说明了取舍和验证过程。
- [构建方法](tools/README.md)介绍怎样从 Markdown 和绘图代码生成阅读器及 PDF。
- [参与修订](CONTRIBUTING.md)说明如何报告推导、图示和程序问题。请提供版本、章节和便于复核的最小证据。

原创教材与图示按 [CC BY 4.0](licenses/CC-BY-4.0.txt) 提供，原创代码采用 [MIT](LICENSE) 许可。第三方素材、署名与人工智能辅助编写说明见 [NOTICE](NOTICE.md)。
