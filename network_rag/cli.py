"""Command-line orchestration for academic-paper analysis."""

import argparse
import json
from pathlib import Path
from typing import Any

from .analysis import analyze_with_openai, build_prompt
from .reporting import report_to_markdown


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze dynamics-on-networks PDF papers with RAG."
    )
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("reports"))
    parser.add_argument(
        "--discipline",
        default="complex systems, dynamical systems, and network science",
    )
    parser.add_argument("--embedding-model", default="all-MiniLM-L6-v2")
    parser.add_argument("--llm-model", default="gpt-5-mini")
    parser.add_argument("--chunk-size", type=int, default=450)
    parser.add_argument("--overlap", type=int, default=80)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--dense-weight",
        type=float,
        default=0.65,
        help="Dense score weight in hybrid retrieval (0=BM25, 1=dense)",
    )
    parser.add_argument("--evidence-only", action="store_true")
    return parser.parse_args()


def analyze_pdf(
    pdf_path: Path,
    output_dir: Path,
    embedding_model: Any,
    args: argparse.Namespace,
) -> Path:
    from .parsing import load_paper
    from .retrieval import collect_evidence, detect_formula_candidates, embed_chunks

    chunks = load_paper(pdf_path, args.chunk_size, args.overlap)
    embeddings = embed_chunks(chunks, embedding_model)
    evidence = collect_evidence(
        chunks, embeddings, embedding_model, args.top_k, args.dense_weight
    )
    formulas = detect_formula_candidates(chunks)

    if args.evidence_only:
        payload = {"evidence": evidence, "formula_candidates": formulas}
        output_path = output_dir / f"{pdf_path.stem}.evidence.json"
        output_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return output_path

    prompt = build_prompt(pdf_path.name, evidence, formulas, args.discipline)
    report = analyze_with_openai(prompt, args.llm_model)
    from .validation import validate_report_citations

    citation_warnings = validate_report_citations(
        report, total_pages=max(chunk.page for chunk in chunks)
    )
    if citation_warnings:
        raise RuntimeError(
            "Report citation validation failed:\n- " + "\n- ".join(citation_warnings)
        )
    (output_dir / f"{pdf_path.stem}.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    output_path = output_dir / f"{pdf_path.stem}.md"
    output_path.write_text(report_to_markdown(report), encoding="utf-8")
    return output_path


def main() -> None:
    args = parse_args()
    pdf_files = sorted(args.data.glob("*.pdf")) if args.data.is_dir() else []
    if not pdf_files:
        raise SystemExit(f"No PDF files found in {args.data}")
    if args.top_k <= 0:
        raise SystemExit("--top-k must be greater than 0")
    if not 0 <= args.dense_weight <= 1:
        raise SystemExit("--dense-weight must be between 0 and 1")

    from sentence_transformers import SentenceTransformer

    args.output.mkdir(parents=True, exist_ok=True)
    embedding_model = SentenceTransformer(args.embedding_model)
    for pdf_path in pdf_files:
        output_path = analyze_pdf(pdf_path, args.output, embedding_model, args)
        print(f"Wrote {output_path}")
