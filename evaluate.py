"""Evaluate generated paper reports against the annotated gold set."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "this", "to", "with",
}


def normalize(text: str) -> set[str]:
    """Convert prose or equations into a conservative token set."""
    normalized = (
        text.lower()
        .replace("λ", "lambda")
        .replace("θ", "theta")
        .replace("_", " ")
    )
    tokens = re.findall(r"[a-z0-9]+", normalized)
    return {token for token in tokens if token not in STOPWORDS}


def similarity(left: str, right: str) -> float:
    """Token-level Jaccard similarity, suitable for paraphrased annotations."""
    a, b = normalize(left), normalize(right)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def best_match_recall(gold: Iterable[str], predicted: Iterable[str], threshold: float) -> float:
    gold_items = list(gold)
    predicted_items = list(predicted)
    if not gold_items:
        return 1.0
    matches = sum(
        max((similarity(g, p) for p in predicted_items), default=0.0) >= threshold
        for g in gold_items
    )
    return matches / len(gold_items)


def pages_from_items(items: Iterable[Any]) -> set[int]:
    pages: set[int] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        raw = item.get("pages", item.get("pdf_pages", []))
        if "pdf_page" in item:
            raw = [item["pdf_page"], *raw]
        pages.update(int(page) for page in raw if isinstance(page, int))
    return pages


def gold_methods(paper: dict[str, Any]) -> list[str]:
    methods = paper.get("methods", paper.get("methods_taxonomy", []))
    return [
        item if isinstance(item, str) else f"{item.get('name', '')} {item.get('description', '')}"
        for item in methods
    ]


def gold_equations(paper: dict[str, Any]) -> list[str]:
    equations = paper.get("equations", paper.get("canonical_equations", []))
    return [item.get("expression", "") for item in equations]


def gold_findings(paper: dict[str, Any]) -> list[str]:
    findings = paper.get("key_findings", paper.get("key_synthesis_findings", []))
    return [item.get("text", "") for item in findings]


def predicted_methods(report: dict[str, Any]) -> list[str]:
    return [
        f"{item.get('name', '')} {item.get('description', '')}"
        for item in report.get("methods", [])
        if isinstance(item, dict)
    ]


def predicted_equations(report: dict[str, Any]) -> list[str]:
    return [
        item.get("expression", "")
        for item in report.get("governing_equations", report.get("formulas", []))
        if isinstance(item, dict)
    ]


def predicted_findings(report: dict[str, Any]) -> list[str]:
    return [
        f"{item.get('finding', '')} {item.get('value', '')}"
        for item in report.get("results", [])
        if isinstance(item, dict)
    ]


def safe_div(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


@dataclass
class PaperMetrics:
    paper_id: str
    equation_recall: float
    method_recall: float
    finding_recall: float
    citation_precision: float
    citation_recall: float
    citation_f1: float
    schema_completeness: float


REQUIRED_REPORT_FIELDS = {
    "title", "research_question", "system_type", "state_variables",
    "network_representation", "governing_equations", "methods",
    "topology_dynamics_links", "phenomena", "results", "assumptions",
    "limitations", "plain_language_summary",
}


def evaluate_paper(
    paper_id: str,
    gold: dict[str, Any],
    report: dict[str, Any],
    threshold: float = 0.35,
) -> PaperMetrics:
    eq_recall = best_match_recall(gold_equations(gold), predicted_equations(report), threshold)
    method_recall = best_match_recall(gold_methods(gold), predicted_methods(report), threshold)
    finding_recall = best_match_recall(gold_findings(gold), predicted_findings(report), threshold)

    gold_pages = (
        pages_from_items(gold.get("equations", gold.get("canonical_equations", [])))
        | pages_from_items(gold.get("methods", []))
        | pages_from_items(gold.get("key_findings", gold.get("key_synthesis_findings", [])))
    )
    predicted_pages = (
        pages_from_items(report.get("governing_equations", report.get("formulas", [])))
        | pages_from_items(report.get("methods", []))
        | pages_from_items(report.get("results", []))
    )
    correct_pages = gold_pages & predicted_pages
    precision = safe_div(len(correct_pages), len(predicted_pages))
    recall = safe_div(len(correct_pages), len(gold_pages))
    f1 = safe_div(2 * len(correct_pages), len(predicted_pages) + len(gold_pages))
    completeness = len(REQUIRED_REPORT_FIELDS & report.keys()) / len(REQUIRED_REPORT_FIELDS)

    return PaperMetrics(
        paper_id=paper_id,
        equation_recall=eq_recall,
        method_recall=method_recall,
        finding_recall=finding_recall,
        citation_precision=precision,
        citation_recall=recall,
        citation_f1=f1,
        schema_completeness=completeness,
    )


def macro_average(metrics: list[PaperMetrics]) -> dict[str, float]:
    fields = [name for name in PaperMetrics.__dataclass_fields__ if name != "paper_id"]
    if not metrics:
        return {name: 0.0 for name in fields}
    return {
        name: sum(getattr(metric, name) for metric in metrics) / len(metrics)
        for name in fields
    }


def evaluate_directory(
    gold_path: Path, predictions_dir: Path, threshold: float
) -> dict[str, Any]:
    gold_data = json.loads(gold_path.read_text(encoding="utf-8"))
    metrics: list[PaperMetrics] = []
    missing: list[str] = []
    for paper in gold_data["papers"]:
        paper_id = paper["id"]
        prediction_path = predictions_dir / f"{paper_id}.json"
        if not prediction_path.exists():
            missing.append(paper_id)
            continue
        report = json.loads(prediction_path.read_text(encoding="utf-8"))
        metrics.append(evaluate_paper(paper_id, paper, report, threshold))
    return {
        "evaluated_papers": len(metrics),
        "missing_predictions": missing,
        "macro_average": macro_average(metrics),
        "papers": [asdict(metric) for metric in metrics],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gold",
        type=Path,
        default=Path("annotations/classic_network_dynamics_annotations.json"),
    )
    parser.add_argument("--predictions", type=Path, default=Path("reports"))
    parser.add_argument("--output", type=Path, default=Path("evaluation_results.json"))
    parser.add_argument("--threshold", type=float, default=0.35)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not 0 <= args.threshold <= 1:
        raise SystemExit("--threshold must be between 0 and 1")
    result = evaluate_directory(args.gold, args.predictions, args.threshold)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["macro_average"], indent=2))
    if result["missing_predictions"]:
        print("Missing:", ", ".join(result["missing_predictions"]))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
