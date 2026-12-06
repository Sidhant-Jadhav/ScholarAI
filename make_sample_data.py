"""Create original, copyright-safe sample PDFs for the project demo."""
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).parent / "sample_data"


def make_pdf(output: Path, pages: list[str]) -> None:
    document = fitz.open()
    for text in pages:
        page = document.new_page()
        page.insert_textbox(fitz.Rect(60, 60, 550, 740), text, fontsize=11, lineheight=1.35)
    document.save(output)
    document.close()


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    notes = (ROOT / "reference_text.md").read_text(encoding="utf-8")
    sections = notes.split("## Page ")[1:]
    pages = [part.split("\n", 1)[1].strip() for part in sections]
    make_pdf(ROOT / "sample_reference.pdf", pages)
    bank = (ROOT / "question_bank.txt").read_text(encoding="utf-8").split("Module ")[1:]
    make_pdf(ROOT / "sample_question_bank.pdf", [f"Module {part}" for part in bank])
