# ScholarAI Cloud Deployment Readiness Report

**Audit date:** 2026-12-06
**Overall status: NOT READY — BLOCKERS REMAIN**

The existing app has been prepared for a zero-cost Community Cloud deployment, but it has not been launched. The Linux dependency install and hosted resource behavior remain unverified; two synthetic live Groq connection attempts could not reach Groq from this environment. A measured ~582 MB model working set is close to Streamlit's published 690 MB lower resource figure. These are material uncertainties for a cloud deployment. No repository was pushed, no app was deployed, no paid service was enabled, and no API key was printed.

## Summary and blockers

| Area | Result | Evidence / limitation |
|---|---|---|
| Existing local app | Passed | 37 automated tests; Streamlit AppTest exercises uploads, roles, question bank, chat, page summary and clear-workspace flow. |
| Local textbook limits | Passed | Defaults remain 100 MB and 2,000 PDF pages. A synthetic 930-page PDF was indexed with the real local embedding model. |
| Session isolation | Passed programmatically | Two independent `Pipeline` objects, their FAISS indexes, answer state and quota timestamps remain separate; clearing one pipeline leaves the other intact. Independent browser sessions were not tested. |
| Privacy/storage behavior | Passed in current code | Removed SQLite/file persistence code paths. Both local and cloud user data remain in session memory. Existing ignored `.scholarai_data/` was left untouched and is no longer used by the app. |
| Dependency health on Windows | Passed | Python 3.11.9; pinned direct versions; `pip check` reports no broken requirements. The installed PyTorch build is CPU-only. |
| Linux install/runtime | **Unverified blocker** | WSL is not installed and Docker is not installed. Linux dependency resolution and Linux FAISS/PyMuPDF/model startup were not run. |
| Live Groq | **Failed to reach; credential validity unknown** | Two small synthetic connection attempts failed before receiving a response. The key value was never printed. The account's free-tier model access remains unknown. |
| Cloud memory fit | **Unverified blocker** | Local model RSS was 582.2 MB before indexing; the full synthetic 930-page run reached 617.5 MB. The assigned Cloud instance and actual app overhead are unknown. |
| GitHub / Community Cloud | Not performed | Local Git initialization succeeded and reviewed project files are staged. Nothing is committed, pushed, or deployed. Approval and manual account actions are still required. |

## Implemented behavior

- Kept local PDF support at 100 MB/2,000 pages per file and added separate local session ceilings (50 documents, 1,000 MB, 10,000 selected pages by default).
- Set separate, configurable Community Cloud defaults: 10 MB/150 pages per file, 3 documents, 30 MB and 500 selected pages per session.
- Enforced the effective per-file size in `st.file_uploader` and again in the pipeline; validated PDF content through PyMuPDF, with clear errors for malformed, encrypted, empty and zero-page documents.
- Preserved optional page-range indexing and original document names, one-based PDF page numbers, chunk identifiers and citation metadata. Existing identical document/range inputs reuse the active session index; after session loss, re-indexing is expected.
- Extracted pages incrementally, embedded/indexed bounded batches, checked available RAM at deployment-appropriate thresholds, serialized indexing and model inference across sessions, and converted memory errors into retry guidance.
- Added progress values for pages, chunks and embeddings. Clearing a workspace releases the session's documents/indexes, chat, generated answers and upload widget state.
- Added cloud caps: 16 chunks per embedding/index batch, model encode batch 8, retrieval top-k 4, question length 4,000 characters, evidence context 8,000 characters, generation maximum 600 tokens, question-bank batch 3, and 10 generation calls per session per 10 minutes.
- Added a thread-safe process-wide 20-requests-per-minute Groq limiter, configurable 30-second request timeout, zero automatic SDK retries, specific 401/403/404/429 and connection/timeout messages, and retrieval-only fallback. Process/session limits reset on restart and cannot coordinate across multiple instances.
- Kept the shared MiniLM model cached once per process with a lock that prevents duplicate first loads; user documents, extracted pages, chunks, FAISS indexes, chats and generated answers are only held by their own Streamlit session.
- Removed SQLite persistence and its tests/module. Updated the in-app privacy message: PDFs are processed on the app host, and relevant passages/questions are sent to Groq if generation is enabled. Third-party retention is not promised or controlled by ScholarAI.
- Pinned runtime dependencies and separated pytest/ReportLab into `requirements-dev.txt`. PyTorch is selected from the official CPU wheel index; the app uses CPU and FAISS CPU. No additional system package file or paid provider is configured.
- Set Streamlit browser error details to `none`, disabled usage telemetry in project config, kept `.env`/Streamlit secrets/model caches/uploads/indexes/logs ignored, and preserved the original synthetic sample PDFs.

## Configuration and runtime

### Tested local environment

- Windows environment, Python 3.11.9 (`.venv`).
- Runtime pins: Streamlit 1.68.0; PyMuPDF 1.28.2; Sentence Transformers 5.7.0; PyTorch 2.15.0 CPU (`torch.__version__` reports `2.15.0+cpu`); FAISS CPU 1.16.1; NumPy 1.26.4; pandas 2.3.3; PyArrow 19.0.1; OpenAI client 2.54.0; python-dotenv 1.2.4.
- Development pins: pytest 8.4.2 and ReportLab 4.5.1.
- `pip check`: **No broken requirements found.**
- Streamlit's official deployment documentation says Python 3.11 is supported. Community Cloud currently defaults to 3.12; choose 3.11 in the deployment's advanced settings for parity with this tested local environment. [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

### Cloud defaults

The values are conservative application limits, not Cloud instance guarantees. They can be changed in Streamlit secrets. Local equivalents are in `.env.example`.

| Resource | Local default | Cloud default |
|---|---:|---:|
| File size / PDF pages | 100 MB / 2,000 | 10 MB / 150 |
| Documents / session | 50 | 3 |
| Total file bytes / session | 1,000 MB | 30 MB |
| Selected pages / session | 10,000 | 500 |
| Embedding chunks / encode batch | 128 / 32 | 16 / 8 |
| Retrieval top-k | 12 maximum | 4 maximum |
| Question / evidence characters | 12,000 / 16,000 | 4,000 / 8,000 |
| Answer generation tokens | 1,200 maximum | 600 maximum |
| Question-bank generation batch | 20 | 3 |
| Per-session generation quota | No app session quota | 10 requests / 10 minutes |
| Process-wide Groq requests | 20 / minute | 20 / minute |
| Groq request timeout | 30 seconds | 30 seconds |

Community Cloud's resource page documents approximate limits of 0.078–2 CPU cores and 690 MB–2.7 GB memory, and says the figures were as of February 2024 and can change. The current allocation must be checked in the Cloud workspace. [Streamlit resource limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app#resource-limits) The embedding model's measured RSS is close to the published lower bound, before proving full Streamlit server overhead or concurrent sessions. Model startup or indexing could exceed a lower-tier allocation.

Groq's official model catalog includes `openai/gpt-oss-20b`; provider rate/access limits vary by account and plan. The listed developer-plan values are not evidence of free-tier entitlement. Verify access in the user's Groq account and keep paid billing disabled. [Groq model catalog](https://console.groq.com/docs/models) [Groq rate limits](https://console.groq.com/docs/rate-limits)

## Memory measurements

Measured in a fresh local Python process using Windows `GetProcessMemoryInfo` working-set RSS and the cached local model. No real textbook was read.

| Workload | Result |
|---|---:|
| Fresh Python probe baseline before importing/loading MiniLM | 12.5 MB RSS |
| MiniLM model loaded on CPU | 582.2 MB RSS |
| Original synthetic sample reference, 3 pages / 3 chunks | 597.5 MB RSS |
| Synthetic text PDF, 930 pages / 930 chunks, 0.46 MB PDF | 617.5 MB RSS |

This confirms full 930-page incremental processing with the actual embedder in this Windows process. It does not measure the 20 MB Pressman book, Streamlit server overhead, temporary Cloud builds, peak memory across simultaneous users, or Cloud hardware. The synthetic source was only 0.46 MB and one short text block per page.

## Security and privacy review

- `.env` and `.streamlit/secrets.toml` are excluded by `.gitignore`; the ignore patterns were checked. The newly initialized Git repository has no earlier history to audit. Its staged filenames were reviewed and contain only project files and the two synthetic sample PDFs.
- A source/document scan found no `gsk_...` Groq key pattern outside `.env`. The local key is configured, was not printed, and was not copied into code, docs, examples, tests or Git.
- `.env` local configuration was updated only to set the cloud defaults to 10 MB/150 pages and remove obsolete `LOCAL_STORAGE_*` options; the API-key line was preserved and never displayed.
- No hardcoded Desktop/Downloads/OneDrive paths were found in app, configuration, RAG, UI, test or script code. Application assets use paths relative to `__file__`.
- PDF upload MIME/extension checks are only a convenience; PyMuPDF performs actual parsing. Password-protected files are rejected. A file/page limit is not a complete sandbox for hostile PDFs; PyMuPDF parser vulnerabilities, pathological object structures and abrupt host-level OOM termination remain risks.
- The model prompt frames PDF excerpts as untrusted JSON data, but prompt-injection resistance is not a security guarantee. Streamlit HTML rendering uses unsafe HTML only for static app branding/theme markup; exception details are hidden in the browser. Logs are not configured to print secrets.
- Session-scoped object tests pass. Independent browser-context testing, a multi-instance deployment test, CVE/advisory scan and third-party privacy-policy review remain unverified. Per-process quotas are not authentication or robust abuse prevention. This prototype has no user sign-in and uses the app owner's shared Groq credential.
- The existing `.scholarai_data/` directory was left untouched because it may contain old local data. The current app does not use it. It remains ignored; the user should decide separately whether to back it up or remove it.

## Actual checks

| Check | Result |
|---|---|
| `\.venv\Scripts\python.exe -m pytest -q` | **37 passed, 0 failed, 0 skipped** |
| `\.venv\Scripts\python.exe scripts\smoke_ui.py` | **Passed**: multi-PDF upload, role assignment, Overview metrics, Question Bank, retrieval-only chat, page-range summary and clear-workspace state; no app exceptions. Cached MiniLM weights were used offline. |
| `\.venv\Scripts\python.exe -m pip check` | **Passed**: no broken requirements found. |
| Synthetic 930-page PDF using real local model | **Passed**: 930 original page records and chunks; 617.5 MB peak observed RSS in the measurement process. |
| Two live synthetic Groq connection attempts | **Failed before response**: server could not reach Groq. Credential validity/model entitlement remain unknown. No API key value was output. |
| Linux clean install / FAISS and PyMuPDF runtime | **Not run**: WSL is not installed and Docker is not installed; no large tools were installed. |
| Independent browser sessions / hosted deployment | **Not run**: no public deployment was created; user approval and GitHub account actions are pending. |
| Streamlit startup from a clean remote build | **Not verified**: local AppTest passed, but Cloud's resolver, first model download, memory allocation and runtime logs have not been exercised. |

## GitHub readiness and exact commands

`git init -b main` succeeded locally after a one-time permission grant limited to `.git` metadata. Reviewed project source, tests, documentation and the two original synthetic sample PDFs are staged. Nothing is committed, pushed or published. The external college guideline PDF and uploaded textbooks are not staged; `.env`, Streamlit secrets, the virtual environment and `.scholarai_data/` are ignored.

After you review the project and create an empty GitHub repository, use PowerShell from this directory:

```powershell
git status --short
git check-ignore -v .env .streamlit/secrets.toml .venv .scholarai_data
git diff --cached --name-only
git diff --cached --check
git status --short
```

Confirm the staged list includes only the synthetic demo PDFs, not local secrets, textbooks, `.scholarai_data`, model files or college guidelines. If you change or add files, stage only the reviewed paths with the `git add` command in `DEPLOYMENT.md`. Then commit and connect the repository:

```powershell
git commit -m "Prepare ScholarAI for cloud deployment"
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

If `origin` exists, inspect it with `git remote -v` instead of adding another one. No push has been performed.

## Exact Streamlit Community Cloud steps

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub and grant access to the reviewed repository.
2. Create an app and select the repository, `main` branch and `app.py` entry point.
3. Open advanced settings and select Python 3.11.
4. Paste the placeholder-only example below into the app's Secrets settings. Replace the key placeholder there only; do not commit secrets.

   ```toml
   GROQ_API_KEY = "YOUR_GROQ_API_KEY"
   LLM_MODEL = "openai/gpt-oss-20b"
   LLM_PROVIDER = "groq"
   DEPLOYMENT_MODE = "cloud"
   CLOUD_MAX_UPLOAD_MB = 10
   CLOUD_MAX_PDF_PAGES = 150
   CLOUD_MAX_DOCUMENTS = 3
   CLOUD_MAX_SESSION_MB = 30
   CLOUD_MAX_SESSION_PAGES = 500
   CLOUD_EMBEDDING_CHUNKS_BATCH = 16
   CLOUD_EMBEDDING_ENCODE_BATCH = 8
   CLOUD_MAX_TOP_K = 4
   CLOUD_MAX_CONTEXT_CHARS = 8000
   CLOUD_MAX_QUESTION_CHARS = 4000
   CLOUD_MAX_ANSWER_TOKENS = 600
   CLOUD_MAX_QUESTION_BATCH = 3
   CLOUD_SESSION_REQUESTS = 10
   CLOUD_SESSION_WINDOW_MINUTES = 10
   APP_REQUESTS_PER_MINUTE = 20
   LLM_TIMEOUT_SECONDS = 30
   ```

5. Confirm billing remains disabled and choose app visibility deliberately. A public app allows unauthenticated visitors to use the shared app's Groq credential within the in-memory controls.
6. Deploy only after your approval. Test first with a synthetic sample PDF; inspect build and runtime logs. Confirm model download, memory usage, multiple isolated sessions, and Groq free-tier behavior before uploading academic material.
7. Community Cloud redeploys from the connected GitHub branch. Use the app menu to view logs, reboot, update visibility, or delete the deployment.

See [DEPLOYMENT.md](../DEPLOYMENT.md) for step-by-step GitHub, troubleshooting and privacy notes.

## Remaining limitations and required user actions

- The app is **not ready to be declared cloud-ready** until a clean Linux/Cloud dependency build and startup pass, the model and a synthetic PDF fit the actual assigned Cloud resources, and the existing Groq credential/model are successfully checked under free access.
- Review the code and staged file list. If you approve GitHub publication, create the repository and run the provided push commands; no project file has been published.
- If you approve deployment, create the Community Cloud app and add the key through Secrets only; no app has been deployed.
- Do not upload the 20 MB Pressman textbook to Community Cloud under current defaults; the cloud cap is 10 MB/150 pages. It fits local limits by size/pages, but the actual book was not tested. Local memory, model and PDF text quality still matter.
- If the lower Cloud memory allocation is insufficient, do not simply increase PDF limits. First measure actual instance RAM and consider a lightweight embedding runtime (ONNX) in a separate tested change.
- Current prototype gaps: no OCR for scanned PDFs; no user authentication; no persistent recovery; app-wide quotas do not coordinate across instances; no robust malicious-PDF sandbox; no validation of external provider retention; no production availability, backups or abuse monitoring.
