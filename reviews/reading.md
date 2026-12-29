# 开源教材和公开教材怎样教同一个问题

阅读日期为 2026 年 12 月 29 日。下列记录说明具体采用了哪些教学做法，也列出新读者在相应段落还需要哪一步。对照书目保留各自的版权与许可。本项目自行编写例题、文字和图示。

## 一道问题能带读者走多远

周志华在[《机器学习》的用书说明](https://cs.nju.edu.cn/zhouzh/zhouzh.files/publication/MLbook2016.htm)中用一学期的课时约束选材。[出版社公开的第 1 章](https://www.tup.tsinghua.edu.cn/upload/books/yz/064027-01.pdf)从生活经验引出学习，再用属性和样例引入假设空间。页边小字容纳名词辨析，读者可以先顺着主问题走。对于第一次接触矩阵求导的人，一次从公式跳到结论就可能中断阅读。

[《南瓜书》第 5 章 5.3 节](https://github.com/datawhalechina/pumpkin-book/blob/master/docs/chapter5/chapter5.md)按原书的公式定位，逐项说明误差怎样传回隐层。查找精确，原式和任务定义分在两本书里。把这两种长处合起来，正文应先把一组数算通，在同一章补上一般推导，给推导和原问题之间留下往返路径。读者可以先拿走结论，第二遍再核对每个前提。

## 怎样从概率走到代码

[《动手学深度学习》8.3 节](https://zh.d2l.ai/chapter_recurrent-neural-networks/language-models-and-dataset.html)把联合概率、频数与数据迭代接在一起。[10.7 节](https://zh.d2l.ai/chapter_attention-mechanisms/transformer.html)逐个实现组件，最后真的训练翻译模型。章末把序列长度、替代注意力与计算代价留作开放问题。自学者需要在开放题之前做一次答案唯一的检查，例如改动未来的输入，验证前面位置的输出是否变化。

[Happy-LLM 第 2 章](https://github.com/datawhalechina/happy-llm/tree/main/docs/chapter2)从字典查询引入注意力，[第 5 章](https://github.com/datawhalechina/happy-llm/tree/main/docs/chapter5)把归一化、旋转位置编码和注意力放回同一个模型。[第 8 章](https://github.com/datawhalechina/happy-llm/tree/main/docs/chapter8)深入到训练时工具返回的内容应否计入损失。[准备说明](https://github.com/datawhalechina/happy-llm/blob/main/docs/学习与环境准备.md)列出了远端服务和费用。初学者需要一条在普通电脑上也能试错的路径。这里先把奖励相同、监督位置错一位等情况缩到几行数据，再接触真实模型。

[Hugging Face LLM Course 第 2 章](https://huggingface.co/learn/llm-course/chapter2/4)把切分、编号和解码分开演示，便于检查接口。[第 12 章](https://huggingface.co/learn/llm-course/chapter12/3)用具体论文组织强化学习内容。读史时还要分清算法出现和算法得到广泛应用的时间。[DeepSeekMath](https://arxiv.org/abs/2402.03300)在 2024 年就给出了组相对策略优化，[DeepSeek-R1](https://arxiv.org/abs/2501.12948)在 2025 年报告了它在推理训练中的应用。

## 怎样从模型走向系统

[赵鑫等《大语言模型》公开电子稿](https://llmbook-zh.github.io/LLMBook.pdf)第 5 章从输入表示到注意力和前馈网络，公式密集，技术脉络清楚。第 9 章还按组件分析了计算代价。由式（5.2）至式（5.7），读者需要自己为投影矩阵配好维度。初学者可以先用三个位置看清拼接发生在哪一维，再读一般式。公开稿与后来的印刷版本、配套课件各有范围。

[LLM Universe 第 5 章](https://github.com/datawhalechina/llm-universe/tree/main/notebook/C5%20系统评估与优化)分别调整生成与检索，提醒人检查引用和检索质量。本书把这一思路用于招生日期。两份文件都谈初试时间，哪个年度才满足问题？随书实验保留文件标题中的招生年度、条款中的实际日期与原文链接，读者可以从逐题结果定位错误。
