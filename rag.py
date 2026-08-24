"""Analyze academic PDF papers with retrieval-augmented generation."""

from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


ANALYSIS_QUERIES = {
    "research_question": "research question objective hypothesis motivation contribution",
    "methods": "methodology methods model algorithm experiment dataset sample procedure",
    "formulas": "equation formula mathematical model variable parameter objective function",
    "results": "results findings performance effect estimate table statistical significance",
    "limitations": "limitations threats validity assumptions future work weakness",
}


@dataclass(frozen=True)
class Chunk:
    filename: str
    page: int
    chunk_id: int
    text: str


def read_pdf_pages(file_path: Path) -> list[str]:
    """Extract page-level text so the report can cite page numbers."""
    return [(page.extract_text() or "").strip() for page in PdfReader(file_path).pages]


def chunk_page(text: str, chunk_size: int, overlap: int) -> list[str]:
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Require chunk_size > 0 and 0 <= overlap < chunk_size")
    words = text.split()
    step = chunk_size - overlap
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), step)]


def load_paper(pdf_path: Path, chunk_size: int, overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    chunk_id = 0
    for page_number, page_text in enumerate(read_pdf_pages(pdf_path), start=1):
        for text in chunk_page(page_text, chunk_size, overlap):
            if text.strip():
                chunks.append(Chunk(pdf_path.name, page_number, chunk_id, text))
                chunk_id += 1
    return chunks


def embed_chunks(chunks: list[Chunk], model: SentenceTransformer) -> np.ndarray:
    if not chunks:
        raise ValueError("No extractable PDF text found; scanned PDFs may require OCR")
    return np.asarray(model.encode([c.text for c in chunks], show_progress_bar=True))


def retrieve(
    query: str,
    chunks: list[Chunk],
    embeddings: np.ndarray,
    model: SentenceTransformer,
    top_k: int,
) -> list[dict[str, Any]]:
    scores = cosine_similarity(model.encode([query]), embeddings)[0]
    indices = np.argsort(scores)[::-1][: min(top_k, len(chunks))]
    return [{**asdict(chunks[int(i)]), "score": float(scores[int(i)])} for i in indices]


def collect_evidence(
    chunks: list[Chunk],
    embeddings: np.ndarray,
    model: SentenceTransformer,
    top_k: int,
) -> dict[str, list[dict[str, Any]]]:
    """Run a separate retrieval for every section of the final report."""
    return {
        category: retrieve(query, chunks, embeddings, model, top_k)
        for category, query in ANALYSIS_QUERIES.items()
    }


def detect_formula_candidates(chunks: list[Chunk], limit: int = 30) -> list[dict[str, Any]]:
    """Detect equation-like text as hints; this is not mathematical OCR."""
    pattern = re.compile(
        r"(?:[=≈≤≥∑∫√]|\b(?:min|max|argmin|argmax|log|exp)\b|[A-Za-z]\s*[₀-₉²³^])"
    )
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for chunk in chunks:
        for line in re.split(r"(?<=[.;])\s+|\n", chunk.text):
            candidate = " ".join(line.split())
            if 8 <= len(candidate) <= 350 and pattern.search(candidate) and candidate not in seen:
                seen.add(candidate)
                found.append({"filename": chunk.filename, "page": chunk.page, "text": candidate})
                if len(found) >= limit:
                    return found
    return found


REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "title": {"type": "string"},
        "research_question": {"type": "string"},
        "methods": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["name", "description", "pages"],
            },
        },
        "formulas": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "expression": {"type": "string"},
                    "meaning": {"type": "string"},
                    "variables": {"type": "array", "items": {"type": "string"}},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                    "needs_visual_check": {"type": "boolean"},
                },
                "required": ["expression", "meaning", "variables", "pages", "needs_visual_check"],
            },
        },
        "data_and_experiments": {"type": "array", "items": {"type": "string"}},
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "finding": {"type": "string"},
                    "value": {"type": "string"},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["finding", "value", "pages"],
            },
        },
        "limitations": {"type": "array", "items": {"type": "string"}},
        "plain_language_summary": {"type": "string"},
    },
    "required": ["title", "research_question", "methods", "formulas", "data_and_experiments", "results", "limitations", "plain_language_summary"],
}


def build_prompt(
    filename: str,
    evidence: dict[str, list[dict[str, Any]]],
    formulas: list[dict[str, Any]],
    discipline: str,
) -> str:
    blocks: list[str] = []
    for category, items in evidence.items():
        blocks.append(f"\n## Evidence for {category}")
        for item in items:
            blocks.append(
                f"[Source: {item['filename']}, page {item['page']}, chunk {item['chunk_id']}]\n{item['text']}"
            )
    formula_text = "\n".join(
        f"[Source: {x['filename']}, page {x['page']}] {x['text']}" for x in formulas
    )
    return f"""Analyze {filename!r} for a reader in {discipline}.

Use only the supplied evidence. Do not invent methods, equations, variables, numerical
results, or citations. Every substantive item must include page numbers. Distinguish a
printed equation from an inference. If PDF extraction damaged an equation, preserve the
readable text and mark it for visual checking. Return the required structured data.

Retrieved evidence:
{''.join(blocks)}

Automatically detected equation candidates:
{formula_text or 'None detected'}
"""


def analyze_with_openai(prompt: str, model: str) -> dict[str, Any]:
    from openai import OpenAI

    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("Set the OPENAI_API_KEY environment variable first")
    response = OpenAI().responses.create(
        model=model,
        instructions="You are a careful academic-paper analyst. Ground every claim in evidence.",
        input=prompt,
        text={
            "format": {
                "type": "json_schema",
                "name": "paper_analysis",
                "strict": True,
                "schema": REPORT_SCHEMA,
            }
        },
    )
    return json.loads(response.output_text)


def report_to_markdown(report: dict[str, Any]) -> str:
    lines = [f"# {report['title']}", "", "## Research question", report["research_question"], "", "## Methods"]
    for item in report["methods"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(f"- **{item['name']}** (pp. {pages}): {item['description']}")
    lines += ["", "## Formulas"]
    for item in report["formulas"]:
        pages = ", ".join(map(str, item["pages"]))
        warning = " ⚠ visual check recommended" if item["needs_visual_check"] else ""
        lines += [f"- `{item['expression']}` (pp. {pages}){warning}", f"  - Meaning: {item['meaning']}"]
        if item["variables"]:
            lines.append(f"  - Variables: {'; '.join(item['variables'])}")
    lines += ["", "## Data and experiments"] + [f"- {x}" for x in report["data_and_experiments"]]
    lines += ["", "## Results"]
    for item in report["results"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(f"- {item['finding']} — {item['value']} (pp. {pages})")
    lines += ["", "## Limitations"] + [f"- {x}" for x in report["limitations"]]
    lines += ["", "## Plain-language summary", report["plain_language_summary"], ""]
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    parser.add_argument("--discipline", default="the paper's academic field")
    parser.add_argument("--embedding-model", default="all-MiniLM-L6-v2")
    parser.add_argument("--llm-model", default="gpt-5-mini")
    parser.add_argument("--chunk-size", type=int, default=450)
    parser.add_argument("--overlap", type=int, default=80)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--evidence-only", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pdf_files = sorted(args.data.glob("*.pdf")) if args.data.is_dir() else []
    if not pdf_files:
        raise SystemExit(f"No PDF files found in {args.data}")

    embedding_model = SentenceTransformer(args.embedding_model)
    args.output.mkdir(parents=True, exist_ok=True)
    for pdf_path in pdf_files:
        chunks = load_paper(pdf_path, args.chunk_size, args.overlap)
        embeddings = embed_chunks(chunks, embedding_model)
        evidence = collect_evidence(chunks, embeddings, embedding_model, args.top_k)
        formulas = detect_formula_candidates(chunks)
        if args.evidence_only:
            payload = {"evidence": evidence, "formula_candidates": formulas}
            output_path = args.output / f"{pdf_path.stem}.evidence.json"
            output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        else:
            report = analyze_with_openai(
                build_prompt(pdf_path.name, evidence, formulas, args.discipline), args.llm_model
            )
            (args.output / f"{pdf_path.stem}.json").write_text(
                json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            output_path = args.output / f"{pdf_path.stem}.md"
            output_path.write_text(report_to_markdown(report), encoding="utf-8")
        print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
