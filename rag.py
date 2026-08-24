"""A small local RAG retriever for PDF and TXT documents."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


def read_pdf(file_path: Path) -> str:
    """Extract text from a PDF, skipping pages without extractable text."""
    return "\n".join(
        text
        for page in PdfReader(file_path).pages
        if (text := page.extract_text())
    )


def load_documents(data_folder: Path) -> list[dict[str, str]]:
    """Load non-empty PDF and UTF-8 TXT files from a directory."""
    if not data_folder.is_dir():
        raise FileNotFoundError(f"Data folder does not exist: {data_folder}")

    documents = []
    for file_path in sorted(data_folder.iterdir()):
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            text = read_pdf(file_path)
        elif suffix == ".txt":
            text = file_path.read_text(encoding="utf-8")
        else:
            continue

        if text.strip():
            documents.append({"filename": file_path.name, "text": text})
        else:
            print(f"Warning: skipped empty/unreadable document: {file_path.name}")
    return documents


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split whitespace-delimited words into overlapping chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size")

    words = text.split()
    step = chunk_size - overlap
    return [" ".join(words[start : start + chunk_size]) for start in range(0, len(words), step)]


def build_chunks(
    documents: list[dict[str, str]], chunk_size: int, overlap: int
) -> list[dict[str, Any]]:
    chunks = []
    for document in documents:
        for chunk_id, text in enumerate(chunk_text(document["text"], chunk_size, overlap)):
            chunks.append(
                {"filename": document["filename"], "chunk_id": chunk_id, "text": text}
            )
    return chunks


def build_embedding_index(
    chunks: list[dict[str, Any]], embedding_model: SentenceTransformer
) -> np.ndarray:
    if not chunks:
        raise ValueError("No text chunks were created from the documents")
    return np.asarray(
        embedding_model.encode([chunk["text"] for chunk in chunks], show_progress_bar=True)
    )


def retrieve(
    query: str,
    chunks: list[dict[str, Any]],
    chunk_embeddings: np.ndarray,
    embedding_model: SentenceTransformer,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    if not query.strip():
        return []
    if top_k <= 0:
        raise ValueError("top_k must be greater than 0")

    query_embedding = embedding_model.encode([query])
    similarities = cosine_similarity(query_embedding, chunk_embeddings)[0]
    top_indices = np.argsort(similarities)[::-1][: min(top_k, len(chunks))]
    return [
        {
            **chunks[int(index)],
            "score": float(similarities[int(index)]),
        }
        for index in top_indices
    ]


def build_prompt(query: str, retrieved_chunks: list[dict[str, Any]]) -> str:
    context = "\n\n".join(
        f"[Chunk {i} from {chunk['filename']}]\n{chunk['text']}"
        for i, chunk in enumerate(retrieved_chunks, start=1)
    )
    return f"""You are a helpful research assistant.

Use only the context below to answer the question. If the context is insufficient,
say that the documents do not provide enough information.

Context:
{context}

Question:
{query}

Answer:
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data"), help="PDF/TXT folder")
    parser.add_argument("--model", default="all-MiniLM-L6-v2", help="embedding model")
    parser.add_argument("--chunk-size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=100)
    parser.add_argument("--top-k", type=int, default=3)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    documents = load_documents(args.data)
    if not documents:
        raise SystemExit(f"No non-empty PDF or TXT documents found in {args.data}")

    chunks = build_chunks(documents, args.chunk_size, args.overlap)
    print(f"Loaded {len(documents)} document(s) and created {len(chunks)} chunk(s).")

    embedding_model = SentenceTransformer(args.model)
    chunk_embeddings = build_embedding_index(chunks, embedding_model)

    while True:
        try:
            query = input("\nAsk a question (or type 'exit'): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if query.lower() in {"exit", "quit"}:
            break
        if not query:
            continue

        results = retrieve(
            query, chunks, chunk_embeddings, embedding_model, top_k=args.top_k
        )
        for result in results:
            print(
                f"\n--- {result['filename']} / chunk {result['chunk_id']} "
                f"/ score {result['score']:.4f} ---\n{result['text'][:500]}"
            )
        print("\nPrompt for your LLM:\n")
        print(build_prompt(query, results))


if __name__ == "__main__":
    main()
