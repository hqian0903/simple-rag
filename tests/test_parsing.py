import unittest

from network_rag.parsing import chunk_page


class ChunkingTests(unittest.TestCase):
    def test_overlap_is_preserved(self):
        chunks = chunk_page("one two three four five six", chunk_size=4, overlap=2)
        self.assertEqual(chunks[0], "one two three four")
        self.assertEqual(chunks[1], "three four five six")

    def test_invalid_overlap_is_rejected(self):
        with self.assertRaises(ValueError):
            chunk_page("text", chunk_size=10, overlap=10)

    def test_empty_text_produces_no_chunks(self):
        self.assertEqual(chunk_page("", chunk_size=10, overlap=2), [])


if __name__ == "__main__":
    unittest.main()
