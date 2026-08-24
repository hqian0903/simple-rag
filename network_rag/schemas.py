"""Strict JSON schema for dynamics-on-networks reports."""

from typing import Any


REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "title": {"type": "string"},
        "research_question": {"type": "string"},
        "system_type": {"type": "string"},
        "state_variables": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "symbol": {"type": "string"},
                    "meaning": {"type": "string"},
                    "scope": {"type": "string"},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["symbol", "meaning", "scope", "pages"],
            },
        },
        "network_representation": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "network_type": {"type": "array", "items": {"type": "string"}},
                "construction": {"type": "string"},
                "operators": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "symbol": {"type": "string"},
                            "operator_type": {"type": "string"},
                            "meaning": {"type": "string"},
                            "pages": {"type": "array", "items": {"type": "integer"}},
                        },
                        "required": ["symbol", "operator_type", "meaning", "pages"],
                    },
                },
            },
            "required": ["network_type", "construction", "operators"],
        },
        "governing_equations": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "label": {"type": "string"},
                    "expression": {"type": "string"},
                    "equation_type": {"type": "string"},
                    "meaning": {"type": "string"},
                    "state_variables": {"type": "array", "items": {"type": "string"}},
                    "parameters": {"type": "array", "items": {"type": "string"}},
                    "network_operators": {"type": "array", "items": {"type": "string"}},
                    "used_for": {"type": "string"},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                    "needs_visual_check": {"type": "boolean"},
                },
                "required": [
                    "label", "expression", "equation_type", "meaning",
                    "state_variables", "parameters", "network_operators", "used_for",
                    "pages", "needs_visual_check",
                ],
            },
        },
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
        "topology_dynamics_links": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "topological_quantity": {"type": "string"},
                    "dynamical_quantity": {"type": "string"},
                    "relationship": {"type": "string"},
                    "pages": {"type": "array", "items": {"type": "integer"}},
                },
                "required": [
                    "topological_quantity", "dynamical_quantity", "relationship", "pages"
                ],
            },
        },
        "phenomena": {"type": "array", "items": {"type": "string"}},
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
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "limitations": {"type": "array", "items": {"type": "string"}},
        "plain_language_summary": {"type": "string"},
    },
    "required": [
        "title", "research_question", "system_type", "state_variables",
        "network_representation", "governing_equations", "methods",
        "topology_dynamics_links", "phenomena", "results", "assumptions",
        "limitations", "plain_language_summary",
    ],
}
