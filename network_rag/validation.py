"""Validate page citations in structured reports."""

from typing import Any


CITED_COLLECTIONS = (
    ("state_variables",),
    ("network_representation", "operators"),
    ("governing_equations",),
    ("methods",),
    ("topology_dynamics_links",),
    ("results",),
)


def _get_path(report: dict[str, Any], path: tuple[str, ...]) -> list[Any]:
    current: Any = report
    for key in path:
        if not isinstance(current, dict):
            return []
        current = current.get(key, [])
    return current if isinstance(current, list) else []


def validate_report_citations(report: dict[str, Any], total_pages: int) -> list[str]:
    """Return deterministic warnings for missing or impossible page citations."""
    warnings: list[str] = []
    for path in CITED_COLLECTIONS:
        for index, item in enumerate(_get_path(report, path)):
            label = ".".join(path) + f"[{index}]"
            if not isinstance(item, dict):
                warnings.append(f"{label} is not an object")
                continue
            pages = item.get("pages")
            if not isinstance(pages, list) or not pages:
                warnings.append(f"{label} has no page citation")
                continue
            invalid = [
                page for page in pages
                if not isinstance(page, int) or isinstance(page, bool)
                or page < 1 or page > total_pages
            ]
            if invalid:
                warnings.append(f"{label} has invalid pages: {invalid}")
    return warnings
