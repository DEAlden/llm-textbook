# 配套实验

所有命令从仓库根目录执行。Python 初学者可先读[附录 B](../book/python.md)。若只想查看真实运行结果，直接打开 [results](results/) 或[互动版](../docs/index.html)。互动版在本地计算小例题并回放归档数据。

## 第一次运行

习惯 Jupyter 的读者可以直接下载 [first-lab.ipynb](first-lab.ipynb)。在安装了 PyTorch 的 Python 内核中从头执行即可。笔记内嵌第一章计数所需的三字片段、第六章模型与第十八章的局部窗口实验。普通浏览器可以在 GitHub 预览已有输出。

标准库实验使用 Python 3.10 或更高版本。指定 PyTorch 需要 3.11 或更高版本，推荐 3.12。Windows 可将未激活虚拟环境时的 `python` 换成 `py`，macOS 和 Linux 可换成 `python3`。

```bash
python labs/corpus.py
python labs/gradients.py
python labs/project.py
python labs/project.py "2026年研考初试首日"
python -m unittest discover -s tests -v
```

预期能查到 96 个“权”的后继、39 个落在“利”和“力”之间的样本。梯度更新后的损失约为 0.278447。最后的查询应返回 2025-12-20 和第三十六条。无 PyTorch 时，测试会明确跳过张量实验。

### 只用标准库

| 章 | 命令 | 关键检查 |
|---|---|---|
| 1 | `python labs/corpus.py` | 条文计数与条件概率。加 `--verify-source` 联网回查 |
| 3 | `python labs/gradients.py` | 六个解析梯度与中心差分 |
| 9 | `python labs/decoding.py` | 温度变化后核采样保留的候选 |
| 11 | `python labs/preference.py`、`python labs/policy_step.py` | 正则化奖励、偏好损失与组内优势 |
| 12 | `python labs/budget.py` | 复算 30 条采样输出的投票和候选覆盖 |
| 13 | `python labs/retrieval.py` | 12 题的三种检索排序 |
| 13、20 | `python labs/grounded.py` | 原始回答、标准日期和证据是否一致 |
| 14 | `python labs/tools_demo.py` | 日期工具的合法请求及拒绝情形 |
| 15 | `python labs/modalities.py` | 双向图文损失和局部压缩反例 |
| 16 | `python labs/evaluate.py` | 按题、年度、模板分别计算配对结果 |
| 17 | `python labs/inference.py` | 分块、量化、投机采样与缓存公式 |
| 18 | `python labs/architecture.py` | 显式与递推形式的线性核注意力 |
| 19 | `python labs/model_card.py` | 对照固定修订的模型卡和索引。加 `--online` 联网回查 |
| 20 | `python labs/project.py`、`python labs/transfer.py` | 回放两个年度组的结果 |

### 用 PyTorch 练习

```bash
python -m pip install -r labs/requirements-torch.txt
python labs/attention.py
python labs/attention_paths.py
python labs/heads.py
python labs/worksheet.py
python labs/tiny.py
python labs/train.py
python labs/train.py --diagnostics
python labs/train.py --prefix-audit
python labs/window.py
python labs/proofs.py
```

`tiny.py` 的演示默认种子为 7。要逐个运行第 6 章的初始化，请在根目录执行以下命令。使用单个 CPU 线程。

```bash
python -c "import sys; sys.path.insert(0,'labs'); from tiny import demo; [demo(s) for s in (7,17,27)]"
```

第 8 章默认训练 12 轮。用 `--seeds 7 --epochs 1` 可先检查环境。诊断选项会读取第 7、12 轮的逐位置损失，需要完整训练。完整代码中的小批量数、损失分母和数据划分可直接检查。

### 复跑真实模型

本书在 2026 年 12 月 29 日使用 macOS、Arm CPU、Python 3.12.14、PyTorch 2.16.0 与 Transformers 4.57.6 运行。推理采用单机 32 位浮点计算、显式注意力、2 个 CPU 线程。实验固定 [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775) 版本。模型文件约 0.99 GB，读取时会转换为 32 位，还要为运行环境及激活值留出空间。首次需要从公开模型库下载权重，本书的问答实验无需付费接口。

```bash
python -m pip install -r labs/requirements-model.txt
python labs/real.py --tokens
python labs/real.py
python labs/context.py
python labs/chat_labels.py
python labs/lora.py --objective full
python labs/lora.py --objective pair
python labs/budget.py --generate
python labs/inference.py --inspect
python labs/grounded.py --generate
python labs/choose.py
python labs/transfer.py --generate
python labs/defaults.py --generate
python labs/conditions.py --generate
```

提前下载相同修订的文件后，可给每条命令加 `--local "模型目录"`，离线加载。提供的目录需包含模型配置、分词器文件和 `model.safetensors`。本次使用的权重文件 SHA-256 为 `fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe`。本地路径对应的版本由使用者自行保证，脚本记录的模型标识是实验预设版本。

| 脚本 | 输入与对照 | 归档 |
|---|---|---|
| real | 同一串文字采用不同切分，直接比较下一词元 | [qwen.json](results/qwen.json) |
| context | 切换示例标签与排列，复核所有组合 | [context.json](results/context.json) |
| lora | 变动训练目标，固定初始化与训练设置 | [完整词表](results/lora.json)、[两个候选](results/lora-pair.json) |
| budget | 一个固定种子生成五个候选，保留原文和停止状态 | [budget.json](results/budget.json) |
| inference | 整段重算和增量缓存的末位置分数 | [cache.json](results/cache.json) |
| grounded | 无资料、按正文检索与按招生年度筛选 | [grounded.json](results/grounded.json) |
| choose | 给两个合法日期的完整序列打分 | [choose.json](results/choose.json) |
| transfer | 迁移到早期四份文件，详见[预先约定](project.md) | [transfer.json](results/transfer.json) |

所有输出默认写到终端。需要保存时，请重定向到新文件。实测数值可能受版本、硬件、并行和舍入方式影响，尤其要检查并列项附近的分类与随机抽样。课堂数值示例、计算机上实测的输出和外部报告中的成绩在正文中分别标出。

## 资料来源

[articles.txt](articles.txt) 据[中国政府网](https://www.gov.cn/guoqing/2018-03/22/content_5276318.htm)和[中国人大网](http://www.npc.gov.cn/npc/c2/c30834/201905/t20190521_281393.html)公布的 2018 年修正《中华人民共和国宪法》整理。仅取第一条至第一百四十三条正文，去掉条号、章名、节名与空白，每条一行，保留标点。两个页面提取的正文和计数相同。[contexts.tsv](contexts.tsv) 从条内提取，位置从 1 开始，最多保留至“权”为止的 8 个字符及其后一个字符。文本用于语言统计，法规原文请查上述正式版本。

[notices.json](notices.json) 和 [archive.json](archive.json) 保存教育部各年度招生工作管理规定的必要日期片段，每项带原始网址和条号。文字节选与日程整理用于展示同类资料如何按年度检索。该练习不提供具体考生的报考安排。特殊科目与后续通知需另行查阅。题面和参考日期见 [questions.tsv](questions.tsv) 与 [archive.tsv](archive.tsv)，全部为公开教学题。

第 19 章的 [cards.json](results/cards.json) 记录两份固定模型修订的数值元数据。[原始版本](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/c93e56b88723044caa5fb44d752795e41f7a0cc8)与[低精度版本](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/tree/96ea0a8503cae69ab63ba4710bce595e50d2998e)均有 33 个权重分片。核对时只访问配置、索引和文件清单。

## 第二轮修订补充的实验

**从单头到多头。** `attention_paths.py` 检查遮挡未来之后，输入沿查询、键、值三条路径收到的梯度。`heads.py` 对比逐头循环、并行实现与完整模块。`worksheet.py` 默认为已经实现的参照程序提供测试。将它复制为 `labs/my_heads.py`，在副本中补写 `student_heads`，运行 `python labs/my_heads.py --check`。若首项出错，先检查下标。若只在未来词元改变后出错，先看归一化与掩码的次序。

**同一个模型限制可见范围。** `window.py` 在第 6 章训练输入上单独改变窗口宽度，保留 3 个种子。对照 [window.json](results/window.json)。`train.py --prefix-audit` 改按输入是否已出现未知项计算损失差，结果见 [prefix.json](results/prefix.json)，与按预测目标分组的 [diagnostics.json](results/diagnostics.json) 互相核对。

**标签与后训练。** `chat_labels.py` 按实际对话模板生成 [标签位置与损失](results/chat_labels.json)。`policy_step.py` 用三份候选对照偏好损失与组内更新，见 [policy_step.json](results/policy_step.json)。

**生成设置。** 日期问答自由生成与第 12 章批次数实验均采用模型版本自带的重复惩罚 1.1，修订时将它显式写在程序中。日期问答逐步贪心生成，最多 24 个新词元，允许结束编号 151645 和 151643。第 12 章生成使用温度 0.8、核采样阈值 0.95、top_k 为 0、最多 12 个新词元，只以 151645 结束。日期候选比较直接对未施加重复惩罚的分数按整条路径计分，包含 151645。

- `python labs/defaults.py` 对比原设置与关闭重复惩罚的两组 [采样记录](results/defaults.json)。
- `python labs/conditions.py` 核对开发题上两种惩罚系数与三种决策方式，[逐项记录](results/conditions.json)含结束标记、实际生成编号和分数。两条命令加 `--generate` 会加载模型重新运行。
- [修订说明](../reviews/conditions/README.md)区分原有实验、补充检查与没有改变的判据。

随书 JSON 记录按 UTF-8 编码。做离线检查时，保留原始编号及其顺序。输出长度包括实际生成的结束符，不含右侧填充。判断是否截断应同时看生成上限和结束标记。

## 进阶复查

`python labs/depth.py` 将两条输入有区别的位置向前移一格，在宽度为 2 的窗口中比较一层和两层。除了末次损失，[记录](results/depth.json)还给出两条输入在编号 6 处、每一层输出的最大坐标差。

`python labs/sources.py` 用已登记的[来源清单](source_index.json)比较 24 个归档片段。加 `--online` 后，程序还会逐份读取 8 个公开网页，检查条文、字段和日期片段。若来源改版导致匹配失败，请按该年度的原文复查记录。清单跟随教材版本保存，不能替代重新核对官方原文。
