import unittest

from network_rag.validation import validate_report_citations


class CitationValidationTests(unittest.TestCase):
    def test_valid_pages_pass(self):
        report = {
            "state_variables": [{"pages": [1]}],
            "network_representation": {"operators": [{"pages": [2]}]},
            "governing_equations": [{"pages": [3]}],
            "methods": [{"pages": [2, 3]}],
            "topology_dynamics_links": [{"pages": [4]}],
            "results": [{"pages": [5]}],
        }
        self.assertEqual(validate_report_citations(report, total_pages=5), [])

    def test_missing_and_out_of_range_pages_are_reported(self):
        report = {
            "state_variables": [{"pages": []}],
            "network_representation": {"operators": [{"pages": [0, 7]}]},
        }
        warnings = validate_report_citations(report, total_pages=5)
        self.assertEqual(len(warnings), 2)
        self.assertIn("no page citation", warnings[0])
        self.assertIn("invalid pages", warnings[1])


if __name__ == "__main__":
    unittest.main()
