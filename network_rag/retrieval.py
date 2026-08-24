"""Dense retrieval and equation-candidate discovery."""

from dataclasses import asdict
import math
import re
from typing import Any

import numpy as np

from .models import Chunk


ANALYSIS_QUERIES = {
    "research_question": "research question objective motivation contribution complex system",
    "system_and_variables": "state variable node dynamics oscillator agent compartment parameter initial condition",
    "network_structure": "network topology adjacency matrix Laplacian weighted directed temporal multilayer degree spectrum",
    "governing_equations": "differential equation dynamical system coupling function interaction term Jacobian",
    "analysis_methods": "linear stability bifurcation master stability mean field perturbation spectral numerical simulation",
    "phenomena_and_results": "synchronization transition threshold cascade spreading consensus pattern critical result",
    "assumptions_and_limitations": "assumption approximation validity limitation finite size future work",
}


def tokenize(text: str) -> list[str]:
    normalized = text.lower().replace("λ", " lambda ").replace("θ", " theta ")
    return re.findall(r"[a-z0-9]+", normalized)


def bm25_scores(query: str, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> np.ndarray:
    """Compute BM25 scores without an additional search-engine dependency."""
    documents = [tokenize(chunk.text) for chunk in chunks]
    if not documents:
        return np.array([], dtype=float)
    average_length = sum(map(len, documents)) / len(documents) or 1.0
    query_terms = set(tokenize(query))
    document_frequency = {
        term: sum(term in document for document in documents) for term in query_terms
    }
    scores = np.zeros(len(documents), dtype=float)
    for index, document in enumerate(documents):
        frequencies: dict[str, int] = {}
        for term in document:
            if term in query_terms:
                frequencies[term] = frequencies.get(term, 0) + 1
        for term in query_terms:
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            df = document_frequency[term]
            idf = math.log(1 + (len(documents) - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (
                1 - b + b * len(document) / average_length
            )
            scores[index] += idf * frequency * (k1 + 1) / denominator
    return scores


def minmax(values: np.ndarray) -> np.ndarray:
    if not len(values):
        return values
    low, high = float(values.min()), float(values.max())
    if high == low:
        return np.zeros_like(values, dtype=float)
    return (values - low) / (high - low)


def cosine_scores(query_vector: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    query = np.asarray(query_vector, dtype=float).reshape(-1)
    rows = np.asarray(matrix, dtype=float)
    query_norm = np.linalg.norm(query)
    row_norms = np.linalg.norm(rows, axis=1)
    denominator = row_norms * query_norm
    numerator = rows @ query
    return np.divide(
        numerator,
        denominator,
        out=np.zeros_like(numerator, dtype=float),
        where=denominator != 0,
    )


def embed_chunks(chunks: list[Chunk], model: Any) -> np.ndarray:
    if not chunks:
        raise ValueError("No extractable PDF text found; scanned PDFs may require OCR")
    return np.asarray(model.encode([chunk.text for chunk in chunks], show_progress_bar=True))


def retrieve(
    query: str,
    chunks: list[Chunk],
    embeddings: np.ndarray,
    model: Any,
    top_k: int,
    dense_weight: float = 0.65,
) -> list[dict[str, Any]]:
    if top_k <= 0:
        raise ValueError("top_k must be greater than 0")
    if not 0 <= dense_weight <= 1:
        raise ValueError("dense_weight must be between 0 and 1")
    dense_scores = cosine_scores(model.encode([query])[0], embeddings)
    lexical_scores = bm25_scores(query, chunks)
    scores = dense_weight * minmax(dense_scores) + (1 - dense_weight) * minmax(
        lexical_scores
    )
    candidate_count = min(max(top_k * 3, top_k), len(chunks))
    indices = np.argsort(scores)[::-1][:candidate_count]
    candidates = [
        {
            **asdict(chunks[int(i)]),
            "score": float(scores[int(i)]),
            "dense_score": float(dense_scores[int(i)]),
            "lexical_score": float(lexical_scores[int(i)]),
        }
        for i in indices
    ]
    return rerank_page_diversity(candidates, top_k)


def rerank_page_diversity(
    candidates: list[dict[str, Any]], top_k: int, same_page_penalty: float = 0.08
) -> list[dict[str, Any]]:
    """Greedily retain relevance while discouraging repeated evidence pages."""
    remaining = [dict(item) for item in candidates]
    selected: list[dict[str, Any]] = []
    page_counts: dict[tuple[str, int], int] = {}
    while remaining and len(selected) < top_k:
        best = max(
            remaining,
            key=lambda item: item["score"]
            - same_page_penalty * page_counts.get((item["filename"], item["page"]), 0),
        )
        remaining.remove(best)
        key = (best["filename"], best["page"])
        best["rerank_score"] = best["score"] - same_page_penalty * page_counts.get(key, 0)
        selected.append(best)
        page_counts[key] = page_counts.get(key, 0) + 1
    return selected


def collect_evidence(
    chunks: list[Chunk],
    embeddings: np.ndarray,
    model: Any,
    top_k: int,
    dense_weight: float = 0.65,
) -> dict[str, list[dict[str, Any]]]:
    return {
        category: retrieve(query, chunks, embeddings, model, top_k, dense_weight)
        for category, query in ANALYSIS_QUERIES.items()
    }


def detect_formula_candidates(
    chunks: list[Chunk], limit: int = 30
) -> list[dict[str, Any]]:
    """Detect equation-like text as retrieval hints, not as mathematical OCR."""
    pattern = re.compile(
        r"(?:[=≈≤≥∑∫√]|\b(?:min|max|argmin|argmax|log|exp)\b|[A-Za-z]\s*[₀-₉²³^])"
    )
    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for chunk in chunks:
        for line in re.split(r"(?<=[.;])\s+|\n", chunk.text):
            candidate = " ".join(line.split())
            if (
                8 <= len(candidate) <= 350
                and pattern.search(candidate)
                and candidate not in seen
            ):
                seen.add(candidate)
                found.append(
                    {"filename": chunk.filename, "page": chunk.page, "text": candidate}
                )
                if len(found) >= limit:
                    return found
    return found
