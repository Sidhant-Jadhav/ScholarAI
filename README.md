# ScholarAI

**Your Documents. Your Knowledge. Your AI.**

ScholarAI is an explainable academic assistant that extracts text from PDFs, creates `all-MiniLM-L6-v2` embeddings, retrieves only selected reference passages, and (when configured) asks `openai/gpt-oss-20b` through Groq to draft an answer with source IDs. Both local and cloud deployments keep user documents and study history in the current Streamlit session only. Without an API key, the app shows retrieved passages as a clearly labelled retrieval-only result.

This project addresses the time students spend searching textbooks and matching exam questions to syllabus material. It does not claim perfect grounding or replace checking the cited pages.

## Features

- Upload several PDFs and assign roles: reference textbook, question bank, notes, syllabus, previous question paper, or other.
- Keep a session-only library of PDFs, extracted pages, chunks, and FAISS indexes; document roles and page citations remain available during that session.
- Search and filter the library, change roles, or remove a document and its index from the current session.
- Use a cohesive ScholarAI visual system with original SVG book branding and organized study/tool navigation.
- Local limits default to 100 MB and 2,000 pages per PDF (50 documents, 1,000 MB and 10,000 pages per session); select a page range before indexing. Cloud limits default to 10 MB and 150 pages per PDF (3 documents, 30 MB and 500 pages per session).
- Extract pages incrementally with PDF page numbers and stable document/chunk IDs; embedding and FAISS indexing run in bounded batches with live page, chunk, and embedding counts.
- Check available RAM before large imports, reuse an already indexed document/range in the current session, serialize expensive indexing work, and report memory exhaustion with a retry suggestion.
- Split text into overlapping model-token chunks and embed locally with `all-MiniLM-L6-v2`.
- Search FAISS indexes using normalized vectors and cosine similarity; retrieval is scoped to selected documents.
- Ask questions in several answer styles and show expandable excerpts with source document and PDF page.
- Parse module/question/marks formats from a question bank, edit the extracted list, answer selected questions, and download Markdown.
- Summarize a topic or selected PDF page range. It does not label a small set of retrieved passages as a full-book summary.
- Inspect extraction, chunks, embedding dimensions, retrieval scores, and index size in Developer Lab.
- Use a retrieval-only fallback when Groq is absent or fails.

## Technology

Python 3.11, Streamlit, PyMuPDF, Sentence Transformers (`all-MiniLM-L6-v2`), CPU-only PyTorch, FAISS CPU, NumPy, pandas, PyArrow, OpenAI Python client configured for Groq, and python-dotenv. Pytest and ReportLab are in `requirements-dev.txt`. Runtime versions are pinned in `requirements.txt`; PyTorch is selected from the official CPU wheel index. The embedding model is shared once per process and runs on CPU. Model weights are downloaded on first use and kept in the host's model cache. No paid API is configured as a fallback.

## Architecture

```mermaid
flowchart LR
  U[Student] --> UI[Streamlit UI]
  UI --> P[PDF extraction and page metadata]
  P --> C[Token-aware chunks]
  C --> E[Local MiniLM embeddings]
  E --> V[Per-document FAISS indexes]
  UI --> Q[Question embedding]
  Q --> V
  V --> R[Selected reference excerpts]
  R --> G{Groq configured?}
  G -->|Yes| L[gpt-oss-20b via Groq]
  G -->|No or failed| F[Retrieval-only excerpts]
  L --> CV[Citation ID validation]
  F --> O[Answer with PDF pages]
  CV --> O
```

Read the five detailed diagrams in [docs/architecture.md](docs/architecture.md), the end-to-end report in [docs/project_report.md](docs/project_report.md), and the beginner guide in [docs/learning_guide.md](docs/learning_guide.md).

## Folder structure

```text
app.py, config.py                 Streamlit interface and configuration
ui/                               Shared ScholarAI theme and presentation components
assets/scholarai.svg              Original book-mark logo
rag/                              Extraction, chunking, embeddings, FAISS, QA, summaries, limits
utils/export.py                   Markdown answer export
tests/                            Mocked/unit tests; no API key needed
sample_data/                      Original synthetic demo documents and evaluation set
docs/                             Report, architecture, tests, learning, viva, deployment
AGENTS.md                         Persistent project rules for future sessions
PROJECT_PLAN.md                   Phase progress, blockers and observed test results
```

## Install and run on Windows

Install Python 3.11, then in PowerShell from the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
python make_sample_data.py
streamlit run app.py
```

Open the local URL printed by Streamlit, normally http://localhost:8501. The first run downloads the embedding model (roughly a small model, but the PyTorch dependency makes the environment a larger download). Allow internet access on first run. No files need to be opened in VS Code.

If PowerShell blocks activation, call `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.\.venv\Scripts\streamlit.exe run app.py` directly.

## Configure Groq (optional)

The app defaults to model ID `openai/gpt-oss-20b`. Create a Groq account/key through Groq Console and check that this model is available under your account's free tier before using it. The model appears in Groq's current catalog, but account-specific free-tier access/rate limits cannot be verified without a key. Do not upgrade to a paid tier for this project. Groq uses an OpenAI-compatible endpoint; the application sends only your prompt and retrieved excerpts to Groq. No key means retrieval-only mode.

For local development, copy `.env.example` to `.env` and set `GROQ_API_KEY` in that local file. Never paste a key into chat or commit `.env`. For cloud, use Streamlit's app Secrets and put:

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

Resource limits are independent of the answer-generation provider. Local defaults are 100 MB and 2,000 pages per PDF; cloud defaults are 10 MB and 150 pages. Cloud also limits each session to 3 documents, 30 MB and 500 selected pages. Defaults can be changed through `.env` locally or Streamlit secrets in cloud. `EMBEDDING_CHUNKS_BATCH` and `EMBEDDING_ENCODE_BATCH` tune local batches; `CLOUD_EMBEDDING_CHUNKS_BATCH` and `CLOUD_EMBEDDING_ENCODE_BATCH` tune cloud batches. Cloud mode is inferred from `*.streamlit.app` or explicitly configured above. The file uploader and indexing pipeline both enforce the effective per-file limit; the global Streamlit upload ceiling remains 100 MB to allow the local default.

Both local and cloud data are session-only. Refreshes, disconnects or server restarts may discard documents, extracted text, indexes, chats and generated answers. The `.scholarai_data/` folder is ignored as legacy prototype data but is no longer used by the app.

## Tests and evaluation

```powershell
pytest -q
```

Automated tests use synthetic PDFs and mocked model responses; they do not need a Groq key or make live API calls. Results for this checkout are recorded in [docs/test_cases.md](docs/test_cases.md) and updated in `PROJECT_PLAN.md`. The small `sample_data/evaluation.json` set includes three answerable questions and one intentionally unsupported question. Hit@K means at least one relevant expected page/document appeared in the top K results. Do not treat a four-question sample as a general accuracy benchmark.

## Deployment

Follow [DEPLOYMENT.md](DEPLOYMENT.md). Streamlit Community Cloud runs remotely: uploaded PDFs, question text, indexes and answers are handled in the remote session. Only excerpts/questions are sent to Groq when enabled. Public GitHub publication and account-level deployment remain manual user actions.

## Limits and known caveats

- Scanned/image-only PDFs need OCR, which is not included.
- PDF page numbers may differ from printed book page labels.
- Parsing is rule-based and may need edits for unusual question-paper layouts.
- A citation check confirms that an ID came from retrieved context; it does not prove that every claim follows from that text.
- Embeddings run on the host (your computer locally, the remote host in cloud); CPU speed and memory depend on that host. RAM reporting is a working-set estimate; available memory can change during indexing. Text pages, chunks and vectors remain in session memory while the session is active.
- Streamlit documents approximate Community Cloud resource limits of 0.078–2 CPU cores and 690 MB–2.7 GB RAM (published as of February 2024 and subject to change). The cloud defaults are safeguards, not a guarantee that a large book fits every assigned instance. The first model download and load also consumes time and memory.
- Uploaded PDFs are transmitted to and processed on the app server. Relevant excerpts and questions are sent to Groq if generation is enabled. Both providers have their own data policies; do not upload sensitive material unless those policies are acceptable.
- Per-session and process-wide request limits are in memory and reset after a process restart. They cannot prevent abuse across multiple server instances. The app owner’s Groq credential is shared; bring-your-own keys are not supported.
- Full-document hierarchical summarization, Ollama, MCQ/flashcard generation, and PDF export are not implemented.
- The application has not been deployed to Streamlit Community Cloud. Windows tests do not prove Linux wheel resolution or cloud resource fit; Linux/WSL/Docker are unavailable in the current workspace.

## Next steps

Improve question extraction, calibrate the relevance threshold on a larger labeled set, validate answers with a human rubric, consider a lightweight ONNX embedding option, then deploy only after review.
