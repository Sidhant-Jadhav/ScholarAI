"""Citation identifiers are assigned from retrieved context and checked locally."""
from __future__ import annotations

import re

from rag.models import RetrievedChunk

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")


def source_map(sources: list[RetrievedChunk]) -> dict[str, RetrievedChunk]:
    """Assign short per-answer IDs in the same order as retrieved excerpts."""
    return {f"S{i}": source for i, source in enumerate(sources, start=1)}


def validate_citations(answer: str, sources: list[RetrievedChunk]) -> tuple[bool, list[str]]:
    """Return validity and any invented source IDs; empty source sets are invalid."""
    allowed = set(source_map(sources))
    found = set(CITATION_PATTERN.findall(answer))
    invalid = sorted(found - allowed)
    return bool(found) and not invalid, invalid
