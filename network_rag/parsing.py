"""PDF extraction and page-aware chunking."""

from pathlib import Path

from pypdf import PdfReader

from .models import Chunk


def read_pdf_pages(file_path: Path) -> list[str]:
    """Extract page-level text so downstream claims can retain page citations."""
    return [(page.extract_text() or "").strip() for page in PdfReader(file_path).pages]


def chunk_page(text: str, chunk_size: int, overlap: int) -> list[str]:
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Require chunk_size > 0 and 0 <= overlap < chunk_size")
    words = text.split()
    step = chunk_size - overlap
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), step)]


def load_paper(pdf_path: Path, chunk_size: int, overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    chunk_id = 0
    for page_number, page_text in enumerate(read_pdf_pages(pdf_path), start=1):
        for text in chunk_page(page_text, chunk_size, overlap):
            if text.strip():
                chunks.append(Chunk(pdf_path.name, page_number, chunk_id, text))
                chunk_id += 1
    return chunks
