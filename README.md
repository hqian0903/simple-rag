# Academic Paper RAG Analyzer

一个面向学术论文的 RAG 分析工具。它会针对每篇 PDF 自动生成结构化报告：

- 研究问题与论文贡献
- 研究方法和实验设计
- 关键公式、变量含义及公式所在页码
- 数据集、样本和实验设置
- 主要结果与数值
- 局限性与通俗总结

方法、公式和结果都要求附带 PDF 页码。报告同时输出 Markdown 和 JSON。

## 工作流程

1. 按页读取 PDF 并保留页码。
2. 将每页切分成带重叠的文本块。
3. 分别检索“方法、公式、结果、局限性”等主题的证据。
4. 检测可能的公式文本。
5. 使用 OpenAI Responses API 和 JSON Schema 生成固定结构的报告。

## 安装

需要 Python 3.10 或更高版本。

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 使用

把论文放入 `data/`，设置 API key，然后运行：

```powershell
$env:OPENAI_API_KEY="your-api-key"
python rag.py --data data --discipline "你的专业名称"
```

结果保存在 `reports/`：`paper-name.md` 是阅读报告，`paper-name.json` 是结构化数据。

只进行本地检索、不把片段发送给 LLM：

```bash
python rag.py --data data --evidence-only
```

## 公式提取限制

复杂公式、双栏排版和扫描件可能发生字符丢失或顺序错乱。报告中的
`needs_visual_check` 会标记应回到原 PDF 核对的公式。扫描件需要先做 OCR；
高精度 LaTeX 识别可在后续版本接入专门的数学 OCR。

## 隐私

默认模式会把检索到的论文片段发送给所配置的 OpenAI API。敏感或未公开论文
可以使用 `--evidence-only`，该模式只在本地生成证据 JSON。
