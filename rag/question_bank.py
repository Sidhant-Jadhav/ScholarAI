"""Rule-based question bank extraction; uncertain metadata is left blank."""
from __future__ import annotations

import re
from dataclasses import dataclass
from collections.abc import Iterable


@dataclass
class ExamQuestion:
    question_id: str
    module: str | None
    number: str | None
    text: str
    marks: int | None
    topic: str | None = None


MODULE_RE = re.compile(r"\bmodule\s*[-:]?\s*(\d+)\b", re.I)
MARKS_RE = re.compile(r"\[\s*(\d+)\s*(?:marks?|m)\s*\]|\(\s*(\d+)\s*(?:marks?|m)\s*\)", re.I)
QUESTION_RE = re.compile(r"^\s*(?:Q(?:uestion)?\s*)?(\d{1,2})\s*[.)]?[\s]+(.+)$", re.I)


def extract_questions(text: str | Iterable[str]) -> list[ExamQuestion]:
    """Split by module and numbered question; keep continuation lines attached."""
    questions: list[ExamQuestion] = []
    module: str | None = None
    current_number: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_lines, current_number
        body = " ".join(line.strip() for line in current_lines).strip()
        if body:
            mark_match = MARKS_RE.search(body)
            marks = int(next(g for g in mark_match.groups() if g)) if mark_match else None
            clean = MARKS_RE.sub("", body).strip()
            qid = f"M{module or '?'}-Q{current_number or len(questions)+1}"
            questions.append(ExamQuestion(qid, module, current_number, clean, marks))
        current_lines, current_number = [], None

    pages = [text] if isinstance(text, str) else text
    for page_text in pages:
        for line in page_text.splitlines():
            module_match = MODULE_RE.search(line)
            if module_match:
                flush()
                module = module_match.group(1)
                continue
            match = QUESTION_RE.match(line)
            if match:
                flush()
                current_number = match.group(1)
                current_lines = [match.group(2)]
            elif current_lines and line.strip():
                current_lines.append(line.strip())
    flush()
    return questions


def select_module(questions: list[ExamQuestion], module: str) -> list[ExamQuestion]:
    return [question for question in questions if question.module == str(module)]
