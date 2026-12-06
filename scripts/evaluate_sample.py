"""Run the tiny known-answer sample retrieval evaluation with local embeddings."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.evaluation import hit_at_k
from rag.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    pipeline = Pipeline.create()
    reference = pipeline.ingest("sample_reference.pdf", (ROOT / "sample_data/sample_reference.pdf").read_bytes(),
                                "Reference Textbook")
    rows = json.loads((ROOT / "sample_data/evaluation.json").read_text(encoding="utf-8"))
    answerable_hits: list[float] = []
    top_scores: dict[str, list[float]] = {"answerable": [], "unanswerable": []}
    results = []
    for row in rows:
        vector = pipeline.embedder.encode([row["question"]])[0]
        found = pipeline.store.search(vector, {reference.document_id}, top_k=5)
        pages = [item.chunk.page_number for item in found]
        hit = None
        if row["answerable"]:
            hit = hit_at_k([str(page) for page in pages], {str(row["page"])}, 1)
            answerable_hits.append(hit)
            top_scores["answerable"].append(found[0].score if found else 0.0)
        else:
            top_scores["unanswerable"].append(found[0].score if found else 0.0)
        results.append({"question": row["question"], "top_score": round(found[0].score, 3) if found else None,
                        "retrieved_pages": pages, "hit_at_1": hit,
                        "passes_0_30_relevance_floor": bool(found and found[0].score >= 0.30)})
    mean_hit = sum(answerable_hits) / len(answerable_hits) if answerable_hits else 0.0
    print(json.dumps({"results": results, "mean_hit_at_1_answerable": mean_hit,
                      "answerable_top_scores": [round(x, 3) for x in top_scores["answerable"]],
                      "unanswerable_top_scores": [round(x, 3) for x in top_scores["unanswerable"]]}, indent=2))


if __name__ == "__main__":
    main()
