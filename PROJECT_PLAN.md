# ScholarAI Project Plan

## Current objective

Publish and deploy the existing academic RAG application to Streamlit Community Cloud at zero additional cost. Keep local large-textbook support while documenting the actual hosted behavior and remaining provider limitations.

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 0–5 | Project specification, PDF extraction, chunking, local embeddings/FAISS, Groq adapter, chat, question banks, summaries | Implemented; synthetic tests and local UI smoke pass |
| 6 | Reliability, security, resource limits, regression tests | Implemented; 37 automated tests pass (see current test record below) |
| 7 | Linux/Cloud preparation and documentation | Deployed to Streamlit Community Cloud; Python 3.11 dependencies and model startup verified |
| 8 | Hosted smoke checks and handoff documentation | Partially verified; retrieval/indexing work, Groq generation cannot connect from host |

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
- GitHub publication: initial commit `942485c` (`Prepare ScholarAI for cloud deployment`) was pushed to `main` at `https://github.com/Sidhant-Jadhav/ScholarAI`. The repository and hosted app are public as chosen to avoid granting Streamlit broad access to private GitHub repositories. The staged-content security review excluded `.env`, credentials, user textbooks/data, virtual environments, and model caches.
- Hosted deployment: [ScholarAI](https://scholarai-e3npuq7i6ck67ctycypxm5.streamlit.app/) launched on Streamlit Community Cloud from `main` / `app.py` with Python 3.11.18. Build logs showed successful installation from `requirements.txt`; the MiniLM weight load reached 100%.
- Hosted synthetic PDF check: uploaded `scholarai-synthetic.pdf` (1 page, 1.4 KB), indexed it as 1 chunk, and retrieved it through the vector search with its filename and PDF page 1 citation intact. A second synthetic question-bank PDF indexed as 2 pages / 2 chunks and produced four parsed rows. The parser also treated answer-key lines as rows, so question extraction needs a cleaner input format or future parser refinement.
- Hosted generation checks: a grounded Q&A request and a topic summary both returned the retrieval-only fallback with source metadata. The app reported `Groq could not be reached from this server`; application code maps this message to the SDK's `APIConnectionError`. The app did not show an HTTP authentication, quota, or model-access response. The deployed app logs verified build/runtime startup but did not expose a more specific network cause. No key value was read or printed.
- Hosted question-bank check: selected question generation ran and marked the question handled; because the selected reference lacked evidence, the expected result was “The selected reference documents do not contain enough evidence to answer this question.” A provider-backed answer could not be verified while Groq was unreachable.
- Cloud resource configuration displayed in the hosted Settings screen: 10 MB and 150 pages per PDF; 3 documents / 30 MB / 500 pages per session; 16 chunks and model batch 8; 10 generation requests per 10 minutes; 3 questions per batch; 4,000-character questions; 8,000 context characters; 600 output tokens. The effective top-k configuration is 4. Oversized-file rejection was not exercised.
- Session isolation check: a second independent tab/session opened with an empty library while the first session contained the two synthetic PDFs. A separate physical device was not available for testing. The public hosted URL loaded in the browser; accessibility from another device is not independently verified.
- No local tests, benchmarks, or additional optimizations were run during deployment, as requested. The previous record of `37 passed` automated tests remains the latest local test result. No paid plan, subscription, or service was activated.

## Remaining work and limitations

- Restore Groq-backed generation by diagnosing the Streamlit-host-to-Groq connection. The current host test confirms an `APIConnectionError`; no speculative code changes were made. Keep the API key private and do not enable paid billing.
- Optionally verify the app from a separate physical device and exercise a file at the configured cloud limit without exceeding it or consuming unnecessary memory.
- Session-only data is intentionally not recoverable after refresh or restart. Scanned-PDF OCR, authentication/abuse prevention, cross-instance quotas, and full-document hierarchical summaries are not implemented.
