"""Exercise core Streamlit pages with local synthetic PDFs and no live API."""
from __future__ import annotations

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from streamlit.testing.v1 import AppTest

# Keep smoke data in memory and never make a live Groq request.
os.environ["GROQ_API_KEY"] = ""
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]

    next(button for button in app.button if button.label == "My Library").click().run(timeout=120)
    app.file_uploader[0].set_value([
        ("sample_reference.pdf", (ROOT / "sample_data/sample_reference.pdf").read_bytes(), "application/pdf"),
        ("sample_question_bank.pdf", (ROOT / "sample_data/sample_question_bank.pdf").read_bytes(), "application/pdf"),
    ]).run(timeout=120)
    next(button for button in app.button if button.label == "Add to library").click().run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]
    assert len(app.session_state["pipeline"].documents) == 2

    # Default role selector is first; per-document selectors follow in library order.
    assert len(app.selectbox) >= 3
    role_selectors = [box for box in app.selectbox if box.label == "Document role"]
    role_selectors[1].set_value("Question Bank").run(timeout=120)
    pipeline = app.session_state["pipeline"]
    assert sum(record.role == "Question Bank" for record in pipeline.documents.values()) == 1

    next(button for button in app.button if button.label == "Overview").click().run(timeout=120)
    assert [metric.label for metric in app.metric] == ["Documents", "Pages indexed", "Indexed chunks", "Chat turns this session", "Bank questions"]
    assert [metric.value for metric in app.metric][:2] == ["2", "5"], [metric.value for metric in app.metric]

    next(button for button in app.button if button.label == "Question Bank").click().run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]
    assert app.selectbox[0].label == "Question bank"
    assert any("Module" in box.label for box in app.selectbox)

    next(button for button in app.button if button.label == "Ask ScholarAI").click().run(timeout=120)
    app.chat_input[0].set_value("What information is in a packet header?").run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]
    assert any("Retrieval-only mode" in item.value for item in app.markdown)

    next(button for button in app.button if button.label == "Smart Summarizer").click().run(timeout=120)
    scope_radio = next(widget for widget in app.radio if widget.label == "Summary scope")
    scope_radio.set_value("PDF page range").run(timeout=120)
    next(button for button in app.button if button.label == "Create page-range summary").click().run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]
    assert any("selected page excerpts" in item.value for item in app.markdown)

    next(button for button in app.button if button.label == "My Library").click().run(timeout=120)
    next(button for button in app.button if button.label == "Clear all session documents").click().run(timeout=120)
    next(button for button in app.button if button.label == "Confirm clear workspace").click().run(timeout=120)
    assert not app.exception, [item.message for item in app.exception]
    assert not app.session_state["pipeline"].documents
    assert app.session_state["pipeline"].store.vector_count == 0
    assert not app.session_state["chat"]

    print("Streamlit AppTest smoke check passed: multi-upload, role assignment, dashboard, question bank, retrieval-only chat, page summary, and session workspace clear.")


if __name__ == "__main__":
    main()
