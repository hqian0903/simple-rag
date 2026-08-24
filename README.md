# Simple local RAG retriever

This project loads PDF/TXT files, splits them into overlapping chunks, embeds the
chunks with Sentence Transformers, retrieves the most relevant chunks, and prints
a grounded prompt that can be sent to an LLM.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Put PDF or UTF-8 TXT documents in a `data` folder, then run:

```bash
python rag.py --data data
```

Useful options include `--top-k`, `--chunk-size`, `--overlap`, and `--model`.
The first run downloads the embedding model. Image-only/scanned PDFs require OCR
before this script can extract their text.
