import unittest

from evaluate import (
    best_match_recall,
    evaluate_paper,
    normalize,
    pages_from_items,
)


class EvaluationTests(unittest.TestCase):
    def test_normalize_handles_greek_symbols(self):
        self.assertIn("lambda", normalize("λ_max is the largest eigenvalue"))

    def test_best_match_recall_accepts_paraphrases_with_shared_terms(self):
        gold = ["linear stability analysis using the graph Laplacian"]
        predicted = ["Graph Laplacian linear stability method"]
        self.assertEqual(best_match_recall(gold, predicted, 0.5), 1.0)

    def test_pages_accept_singular_and_plural_fields(self):
        items = [{"pdf_page": 2}, {"pages": [3, 4]}, {"pdf_pages": [5]}]
        self.assertEqual(pages_from_items(items), {2, 3, 4, 5})

    def test_perfect_minimal_report(self):
        gold = {
            "equations": [{"expression": "dx dt adjacency coupling", "pdf_page": 2}],
            "methods": [{"name": "linear stability", "description": "", "pdf_pages": [2]}],
            "key_findings": [{"text": "largest eigenvalue controls threshold", "pdf_page": 2}],
        }
        report = {
            "title": "Test",
            "research_question": "Test",
            "system_type": "network ODE",
            "state_variables": [],
            "network_representation": {
                "network_type": ["undirected"],
                "construction": "test",
                "operators": [],
            },
            "methods": [{"name": "linear stability", "description": "", "pages": [2]}],
            "governing_equations": [
                {"expression": "dx dt adjacency coupling", "pages": [2]}
            ],
            "topology_dynamics_links": [],
            "phenomena": [],
            "results": [{"finding": "largest eigenvalue controls threshold", "value": "", "pages": [2]}],
            "assumptions": [],
            "limitations": [],
            "plain_language_summary": "Test",
        }
        metrics = evaluate_paper("test", gold, report)
        self.assertEqual(metrics.equation_recall, 1.0)
        self.assertEqual(metrics.method_recall, 1.0)
        self.assertEqual(metrics.finding_recall, 1.0)
        self.assertEqual(metrics.citation_f1, 1.0)
        self.assertEqual(metrics.schema_completeness, 1.0)


if __name__ == "__main__":
    unittest.main()
