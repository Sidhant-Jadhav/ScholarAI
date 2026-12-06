# Testing and evaluation record

## Automated coverage

The `tests/` suite covers local/cloud resource settings and cloud RAM preflight thresholds; incremental text extraction and one-based PDF page metadata; invalid, empty, encrypted and image-only PDFs; token-aware chunking; FAISS similarity, document filtering and removal; question-bank parsing; citation validation; retrieval-only and unsupported-answer behavior; prompt-injection framing; missing API keys; mocked API failures and output; page summaries; evaluation metrics; synthetic 930-page indexing and bounded embedding batches; duplicate reuse; independent pipeline/index and answer-state isolation; per-session quotas; process-wide rate limiting; session resource caps; and oversized context fallback.

All automated API responses are mocked. Tests do not need a Groq key, paid service, or a live API call.

## Latest run

Command: `\.venv\Scripts\python.exe -m pytest -q`

Result: **37 passed, 0 failed, 0 skipped** (2026-12-06, Windows, Python 3.11.9).

| Result type | Count | Notes |
|---|---:|---|
| Passed | 37 | Latest full automated suite, including synthetic 930-page processing and concurrent model initialization |
| Failed | 0 | Latest full automated suite |
| Skipped | 0 | Latest full automated suite |
| Manual UI smoke | Passed | Streamlit AppTest multi-upload, role assignment, Overview, Question Bank, retrieval-only chat, page-range summary, and confirmed session workspace clear |
| Dependency check | Passed | `python -m pip check`: no broken requirements found |
| Live Groq | Not verified | A synthetic request was attempted; outbound Groq access failed from this environment. No API key was printed. |
| Linux/cloud | Not verified | WSL and Docker are unavailable; no public deployment was launched. |

The smoke harness used the cached MiniLM model in offline mode. A `ScriptRunContext` warning is expected when using Streamlit AppTest; the smoke completed without app exceptions.

## Evaluation dataset

`sample_data/evaluation.json` contains three answerable synthetic questions and one intentionally unanswerable question. The prior local MiniLM/FAISS check returned Hit@1 for all three answerable questions; the unsupported example scored 0.095. This is only a tiny smoke-test corpus. It is not a general quality benchmark. Citation-ID validation checks that a source ID exists in retrieved context; it does not prove every answer claim is entailed by its source.
