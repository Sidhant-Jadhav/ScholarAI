"""Shared data structures used across the RAG pipeline."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PageText:
    document_id: str
    document_name: str
    role: str
    page_number: int  # One-based PDF page, not a printed textbook page.
    text: str


@dataclass
class TextChunk:
    chunk_id: str
    document_id: str
    document_name: str
    role: str
    page_number: int
    text: str
    token_count: int = 0

    def metadata(self) -> dict[str, Any]:
        return {"chunk_id": self.chunk_id, "document_id": self.document_id,
                "document_name": self.document_name, "role": self.role,
                "page_number": self.page_number, "token_count": self.token_count}


@dataclass
class RetrievedChunk:
    chunk: TextChunk
    score: float


@dataclass
class Answer:
    text: str
    sources: list[RetrievedChunk] = field(default_factory=list)
    mode: str = "retrieval-only"
    citations_valid: bool = True
    warning: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
