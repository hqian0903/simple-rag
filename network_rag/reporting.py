"""Render structured analysis as a human-readable Markdown report."""

from typing import Any


def report_to_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# {report['title']}",
        "",
        "## Research question",
        report["research_question"],
        "",
        "## System type",
        report["system_type"],
        "",
        "## State variables",
    ]
    for item in report["state_variables"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(
            f"- **{item['symbol']}** ({item['scope']}; pp. {pages}): {item['meaning']}"
        )

    network = report["network_representation"]
    lines += ["", "## Network representation"]
    lines.append(f"- Types: {', '.join(network['network_type'])}")
    lines.append(f"- Construction: {network['construction']}")
    for item in network["operators"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(
            f"- **{item['symbol']}** ({item['operator_type']}; "
            f"pp. {pages}): {item['meaning']}"
        )

    lines += ["", "## Governing equations"]
    for item in report["governing_equations"]:
        pages = ", ".join(map(str, item["pages"]))
        warning = " - visual check recommended" if item["needs_visual_check"] else ""
        lines += [
            f"### {item['label']}",
            f"`{item['expression']}` (pp. {pages}){warning}",
            f"- Type: {item['equation_type']}",
            f"- Meaning: {item['meaning']}",
            f"- State variables: {'; '.join(item['state_variables']) or 'None identified'}",
            f"- Parameters: {'; '.join(item['parameters']) or 'None identified'}",
            f"- Network operators: {'; '.join(item['network_operators']) or 'None identified'}",
            f"- Used for: {item['used_for']}",
        ]

    lines += ["", "## Methods"]
    for item in report["methods"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(f"- **{item['name']}** (pp. {pages}): {item['description']}")

    lines += ["", "## Topology-dynamics relationships"]
    for item in report["topology_dynamics_links"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(
            f"- **{item['topological_quantity']} -> {item['dynamical_quantity']}** "
            f"(pp. {pages}): {item['relationship']}"
        )

    lines += ["", "## Phenomena"] + [f"- {item}" for item in report["phenomena"]]
    lines += ["", "## Results"]
    for item in report["results"]:
        pages = ", ".join(map(str, item["pages"]))
        lines.append(f"- {item['finding']} - {item['value']} (pp. {pages})")
    lines += ["", "## Assumptions"] + [f"- {item}" for item in report["assumptions"]]
    lines += ["", "## Limitations"] + [f"- {item}" for item in report["limitations"]]
    lines += ["", "## Plain-language summary", report["plain_language_summary"], ""]
    return "\n".join(lines)
