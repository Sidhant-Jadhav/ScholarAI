"""Markdown exports for generated study answers."""
from __future__ import annotations


def answers_to_markdown(items: list[dict]) -> str:
    """Format question, answer, and source details without losing PDF page labels."""
    sections = ["# ScholarAI - Generated study answers\n"]
    for item in items:
        sections.append(f"## {item.get('question_id', 'Question')} ({item.get('marks', 'unspecified')} marks)\n")
        sections.append(f"**Question:** {item.get('question', '')}\n\n{item.get('answer', '')}\n")
        for index, source in enumerate(item.get("sources", []), start=1):
            chunk = source.chunk
            sections.append(f"- [S{index}] {chunk.document_name}, PDF page {chunk.page_number}: {chunk.text}\n")
        sections.append("\n---\n")
    return "\n".join(sections)
