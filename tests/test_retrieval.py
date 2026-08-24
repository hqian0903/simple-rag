import unittest

from network_rag.models import Chunk
from network_rag.retrieval import bm25_scores, rerank_page_diversity


class HybridRetrievalTests(unittest.TestCase):
    def test_bm25_prefers_exact_network_terms(self):
        chunks = [
            Chunk("a.pdf", 1, 0, "general discussion of a scientific model"),
            Chunk("a.pdf", 2, 1, "graph Laplacian eigenvalue synchronization threshold"),
        ]
        scores = bm25_scores("Laplacian eigenvalue", chunks)
        self.assertGreater(scores[1], scores[0])

    def test_page_diversity_can_promote_another_page(self):
        candidates = [
            {"filename": "a.pdf", "page": 1, "chunk_id": 0, "score": 1.0},
            {"filename": "a.pdf", "page": 1, "chunk_id": 1, "score": 0.96},
            {"filename": "a.pdf", "page": 2, "chunk_id": 2, "score": 0.93},
        ]
        results = rerank_page_diversity(candidates, top_k=2, same_page_penalty=0.08)
        self.assertEqual([item["page"] for item in results], [1, 2])


if __name__ == "__main__":
    unittest.main()
