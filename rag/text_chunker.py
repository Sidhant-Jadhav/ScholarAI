"""Token-aware text chunking that keeps paragraph boundaries and page metadata."""
from __future__ import annotations

from collections.abc import Callable

from rag.models import PageText, TextChunk


class TextChunker:
    """Split pages into overlapping chunks using a model tokenizer."""

    def __init__(self, tokenizer, chunk_tokens: int = 200, overlap: int = 35):
        if chunk_tokens < 1 or overlap < 0 or overlap >= chunk_tokens:
            raise ValueError("Require chunk_tokens > overlap >= 0.")
        self.tokenizer = tokenizer
        self.chunk_tokens = chunk_tokens
        self.overlap = overlap

    def _encode(self, text: str) -> list[int]:
        return self.tokenizer.encode(text, add_special_tokens=False)

    def _decode(self, token_ids: list[int]) -> str:
        return self.tokenizer.decode(token_ids, skip_special_tokens=True).strip()

    def split_pages(self, pages: list[PageText]) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        for page in pages:
            paragraphs = [p.strip() for p in page.text.split("\n") if p.strip()]
            current: list[int] = []
            for paragraph in paragraphs:
                tokens = self._encode(paragraph)
                while tokens:
                    room = self.chunk_tokens - len(current)
                    current.extend(tokens[:room])
                    tokens = tokens[room:]
                    if len(current) >= self.chunk_tokens:
                        self._append(chunks, page, current)
                        current = current[-self.overlap:] if self.overlap else []
                # Preserve a paragraph break without spending model tokens.
            if current:
                self._append(chunks, page, current)
        return chunks

    def _append(self, chunks: list[TextChunk], page: PageText, token_ids: list[int]) -> None:
        text = self._decode(token_ids)
        if text:
            index = len(chunks) + 1
            chunks.append(TextChunk(f"{page.document_id}:p{page.page_number}:c{index}",
                                    page.document_id, page.document_name, page.role,
                                    page.page_number, text, len(token_ids)))
