"""Prompt construction and structured LLM analysis."""

import json
import os
from typing import Any

from .schemas import REPORT_SCHEMA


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
                f"[Source: {item['filename']}, page {item['page']}, "
                f"chunk {item['chunk_id']}]\n{item['text']}"
            )
    formula_text = "\n".join(
        f"[Source: {item['filename']}, page {item['page']}] {item['text']}"
        for item in formulas
    )
    return f"""Analyze {filename!r} as a dynamics-on-networks paper for a reader in {discipline}.

Use only the supplied evidence. Do not invent methods, equations, variables,
numerical results, or citations. Separate node dynamics from network structure
and coupling. Explicitly distinguish adjacency matrices, graph Laplacians,
Jacobians, and other operators. Capture how a topological quantity changes a
dynamical threshold, stability condition, time scale, or collective phenomenon.
Every substantive item must include page numbers.

Distinguish a printed equation from an inference. If extraction damaged an
equation, preserve the readable text, mark it for visual checking, and do not
reconstruct missing symbols from memory.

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
        instructions=(
            "You are a careful dynamics-on-networks paper analyst. "
            "Ground every claim in supplied evidence."
        ),
        input=prompt,
        text={
            "format": {
                "type": "json_schema",
                "name": "network_dynamics_paper_analysis",
                "strict": True,
                "schema": REPORT_SCHEMA,
            }
        },
    )
    return json.loads(response.output_text)
