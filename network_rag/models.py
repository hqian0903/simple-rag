from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    filename: str
    page: int
    chunk_id: int
    text: str
