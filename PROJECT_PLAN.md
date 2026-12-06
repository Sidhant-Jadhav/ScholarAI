# ScholarAI Project Plan

## Current objective

Prepare the existing academic RAG application for a safe, zero-additional-cost Streamlit Community Cloud deployment without publishing or deploying it. Keep local large-textbook support while adding conservative cloud constraints, per-session isolation, session-only privacy, and deployment documentation.

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 0–5 | Project specification, PDF extraction, chunking, local embeddings/FAISS, Groq adapter, chat, question banks, summaries | Implemented; synthetic tests and local UI smoke pass |
| 6 | Reliability, security, resource limits, regression tests | Implemented; 37 automated tests pass (see current test record below) |
| 7 | Linux/Cloud preparation and documentation | Prepared with limitations; Linux build, live Groq and hosted deployment not verified |
| 8 | Optional enhancements | Deferred |

## Cloud audit changes

- Removed the SQLite/file persistence module and all application integration. Both local and cloud document libraries, chats, question answers, extracted text, and indexes now live in Streamlit session state only. The existing `.scholarai_data/` folder was not inspected or deleted; current code does not read or write it.
- Added per-deployment limits. Local defaults remain 100 MB/2,000 pages per PDF, with 50 documents/1,000 MB/10,000 selected pages per session. Cloud defaults are 10 MB/150 pages per PDF and 3 documents/30 MB/500 selected pages per session.
- Added per-widget file-size limits; cloud widgets reject files above the configured cloud size before processing. PDF parsing independently validates the file and rejects password-protected, unreadable, empty and zero-page documents.
- Kept page-range selection, incremental page extraction, bounded embeddings/FAISS indexing, duplicate document/range reuse within the current session, original PDF page numbers, file names and chunk citation metadata.
- Added Cloud-specific embedding batch defaults (16 chunks, model batch 8), retrieval cap (4 passages), evidence-context ceiling (8,000 characters), question limit (4,000 characters), answer maximum (600 tokens), question batch (3), and per-session generation allowance (10 calls per 10 minutes).
- Added a thread-safe process-wide 20 requests/minute Groq limiter, configurable 30-second timeout, disabled automatic retries, explicit HTTP 429 messages, oversized-context/question guards and retrieval-only fallback. These in-memory limits reset on process restart and cannot span multiple instances.
- Serialized PDF indexing and embedding-model calls across sessions; a locked model cache ensures concurrent first sessions do not load duplicate copies. Per-session PDF objects, text, chunks, indexes, chats and answers are not placed in global caches.
- Updated `.gitignore`, separated development-only test/PDF-generation dependencies, pinned tested direct runtime packages (including the official CPU-only PyTorch wheel index), and updated privacy and beginner deployment instructions. No `packages.txt` is required by the current Python dependencies.
- Added `docs/cloud_readiness_report.md` with current blockers, measurements, exact repository/deploy steps, and actual validation results.

## Environment and validation

- Local runtime: Windows, Python 3.11.9 in the project `.venv`; Streamlit 1.68.0, PyMuPDF 1.28.2, sentence-transformers 5.7.0, FAISS CPU 1.16.1, NumPy 1.26.4, pandas 2.3.3, PyArrow 19.0.1, OpenAI client 2.54.0.
- `pip check`: no broken requirements found.
- Automated tests: `37 passed` on the latest recorded run (see `docs/test_cases.md` for exact command and outcome). Includes a synthetic 930-page document, bounded batching, duplicate reuse, configured local/cloud resource limits, isolated pipeline/index state, session request quotas, concurrent model initialization, citation metadata, prompt-injection framing and graceful fallbacks.
- `scripts/smoke_ui.py`: passed after the persistence removal and widget-specific upload-size cap; it exercised multi-PDF upload, role assignment, Overview, Question Bank, retrieval-only chat, page-range summary and workspace clearing. The cached embedding model loaded in offline mode.
- Memory probe (Windows working-set RSS): fresh script baseline 12.5 MB; after model load 582.2 MB; sample 3-page PDF indexed with 3 chunks 597.5 MB; synthetic 930-page, 0.46 MB PDF indexed with 930 chunks 617.5 MB. This is a single-process Windows measurement, not a Streamlit Cloud result or peak across concurrent users.
- Streamlit Community Cloud documentation lists approximate resource ranges of 0.078–2 CPU cores and 690 MB–2.7 GB memory, with stated figures as of February 2024 and subject to change. The measured model-only RSS is close to the documented lower memory bound, so low-resource cloud instances may fail before or during PDF indexing.
- Linux execution was unavailable: WSL is not installed and Docker is not installed. Streamlit documentation confirms Python 3.11 is supported, but Linux wheel resolution/startup, FAISS CPU and PyMuPDF runtime compatibility remain unverified here.
- `git init -b main` succeeded after requesting only the repository metadata write denied by the default sandbox. Reviewed source/docs/tests and the synthetic sample PDFs are staged; nothing is committed or pushed. The app has not been published or deployed.
- A live Groq test was attempted with a synthetic prompt; outbound network access blocked both attempts before response. The key value is never printed.

## Remaining work and limitations

- Review the staged file list and make a local commit if desired; no commit exists yet.
- Perform a clean Linux dependency install/start, preferably in a pre-existing Linux runner. Do not install WSL, Docker or large tooling just for this audit.
- Test the actual free Groq credential and free-tier availability without exposing it. A local DNS/network restriction may prevent this; do not enable paid billing.
- Before using a public URL, manually create a GitHub repository, inspect all staged files, add secrets only in Streamlit, and launch a cloud app only after the user approves.
- Session-only data is intentionally not recoverable after refresh or restart. Scanned-PDF OCR, authentication/abuse prevention, cross-instance quotas, and full-document hierarchical summaries are not implemented.
