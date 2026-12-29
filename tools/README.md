# 从书稿构建阅读文件

在仓库根目录运行。需要 Python 3.12、Node.js 及 npm。中文排版需要系统中可用的简体中文字体。书中主要使用宋体与黑体。Linux 可安装 Noto Serif CJK SC 和 Noto Sans CJK SC。字体不同可能改变换行，修改后请看版面记录。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r tools/requirements.txt
npm ci --ignore-scripts
python -m playwright install chromium
python tools/build.py
```

Windows 可直接使用 `.venv\Scripts\python.exe`。已安装 Microsoft Edge 的 macOS 环境默认使用该浏览器的无窗口模式。通过环境变量 `BOOK_BROWSER` 可指定 Playwright 支持的浏览器通道，如 `msedge`。仅生成互动版可用 `python tools/build.py --html-only`，无需启动浏览器。构建不会训练模型，也不会下载权重。

- `book/01.md` 到 `book/20.md` 是正文。二级标题对应一个阅读小节。题解与习题用同一编号。每章在 [quiz.json](../book/quiz.json) 中还有一道自测。
- `tools/figures.py` 从原始数值和随书记录生成 SVG。修改后先重新绘制，再检查文字边界。
- `tools/extra.py` 连接附录、术语索引和正文。主要公式的定位编号依次表示章、节及该节陈列公式的位置。
- `tools/widgets.js` 实现互动实验。`tools/reader.js` 提供搜索、字号、续读和导航。公式由本地 KaTeX 预先排版。
- `docs/index.html` 与 `docs/llm-textbook.pdf` 是阅读文件。PDF 按小节排版，自动生成书签与页码链接。`build/pages.json` 记录每页的占用比例与宽度检查。
- `python -m unittest discover -s tests -v` 复查离线数值与实验记录。`python tools/check_book.py` 检查正文、互动、索引与 PDF。首次下载依赖后，构建和离线检查不需要在线服务。

修订内容时请修改 Markdown、实验或生成程序，再重新构建。生成的阅读文件会在构建时更新。公开发布前应确认新增图形、字体、代码和数据均具备所需使用许可。


## 可选的实验笔记

若改了模型、数据或随书实验，可在有 PyTorch 的 Python 3.12 环境中安装 `nbformat==5.11.1 nbclient==0.11.0 ipykernel==7.4.0`，执行 `python tools/notebook.py --execute`。程序从随书脚本中读取定义，用本地内核运行所有单元并更新 `labs/first-lab.ipynb`。笔记已内嵌所需数据，使用者无需运行构建程序。
