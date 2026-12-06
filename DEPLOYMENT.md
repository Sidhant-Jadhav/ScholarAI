# Deployment guide

## Local use

Use Python 3.11 and the setup commands in `README.md`. For development and tests install `requirements-dev.txt`; Streamlit needs only `requirements.txt`. The app starts with `streamlit run app.py`.

Both local and hosted runs are session-only. Documents, extracted text, embeddings, indexes, chats, and generated answers live in the current Streamlit session's memory. A refresh, disconnect, or server restart may clear them. The app does not write user PDFs or document indexes to disk. `.scholarai_data/` is an ignored legacy folder from an earlier prototype and is not read or written by this version; leave any existing contents alone unless you have independently backed them up and decided to remove them.

Local defaults allow 100 MB/2,000 pages per PDF, with 50 documents, 1,000 MB and 10,000 selected pages per session. Set values from `.env.example` in your private `.env` to change limits. Page-range selection can reduce processing and session memory. The app checks available RAM for larger imports, processes selected pages one at a time, embeds bounded batches and allows only one indexing operation at a time per process. RAM estimates are approximate.

## GitHub setup

The repository is already initialized, committed, and pushed. The initial deployment commit is `942485c` (`Prepare ScholarAI for cloud deployment`).

1. The existing repository is [Sidhant-Jadhav/ScholarAI](https://github.com/Sidhant-Jadhav/ScholarAI), public so Streamlit can connect without broad GitHub access to private repositories. Public repositories expose all tracked source and history. If starting from a fresh copy, create an empty repository and choose visibility deliberately.
2. In PowerShell from the project directory, inspect the existing repository. If starting from a fresh copy instead, initialize it on `main`:

   ```powershell
   git status --short
   ```

   ```powershell
   # Fresh copy only:
   git init -b main
   ```

3. Confirm ignored secrets and local data are excluded. These commands should say the files are ignored (the `.env` check works even though its contents stay private):

   ```powershell
   git check-ignore .env .streamlit/secrets.toml .venv .scholarai_data
   ```

4. Stage reviewed files explicitly. Do not `git add .` until you have inspected every file, including PDFs and hidden files:

   ```powershell
   git add .gitignore .env.example .streamlit/config.toml AGENTS.md README.md DEPLOYMENT.md PROJECT_PLAN.md app.py assets config.py rag docs sample_data scripts tests ui utils requirements.txt requirements-dev.txt pytest.ini make_sample_data.py
   git diff --cached --name-only
   git diff --cached --check
   git status --short
   ```

   Verify that the staged list contains only original synthetic demo PDFs, not a textbook, college guideline PDF, `.env`, `secrets.toml`, caches, or `.scholarai_data`.
5. Commit reviewed changes and push to `main`:

   ```powershell
   git commit -m "Prepare ScholarAI for cloud deployment"
   git push -u origin main
   ```

   The existing `origin` points to `https://github.com/Sidhant-Jadhav/ScholarAI.git`. Inspect it with `git remote -v` if needed. Do not push until the staged files are correct.

The `.gitignore` excludes `.env`, Streamlit secrets, virtual environments, Python/pytest caches, model caches, uploads, private-document folders, generated FAISS/NumPy indexes, temporary files, and logs. It intentionally keeps the original synthetic sample PDFs. Never commit copyrighted textbooks or the private college guidelines.

## Streamlit Community Cloud setup

The current hosted deployment is [ScholarAI](https://scholarai-e3npuq7i6ck67ctycypxm5.streamlit.app/) from `Sidhant-Jadhav/ScholarAI`, branch `main`, entry point `app.py`, Python 3.11.18. The repository and app are public, as chosen to avoid granting Streamlit broad access to private repositories.

The initial cloud build installed `requirements.txt` and loaded the MiniLM embedding model. A synthetic 1-page PDF indexed into one chunk and was retrieved with its filename and PDF page 1 citation. A synthetic 2-page question-bank PDF indexed into two chunks and produced four parsed rows. The parser also treated answer-key lines as rows, so question extraction needs a cleaner input format or future parser refinement. A second independent session started with an empty library while the first session held the synthetic PDFs.

The Settings page displays 10 MB/150 pages per PDF, 3 documents/30 MB/500 pages per session, embedding batches 16/8, 10 requests per 10 minutes, 3 questions per batch, 4,000-character questions, 8,000 context characters, and 600 answer tokens. The effective top-k configuration is 4. The displayed values were checked; oversized-file rejection was not exercised. The public URL loaded in a browser, but a separate physical device was not available for testing.

Groq generation has not passed hosted testing. A synthetic Q&A and topic-summary request both produced the retrieval-only fallback and `Groq could not be reached from this server`. The app maps this message to the Groq SDK's `APIConnectionError`. Startup logs show Python 3.11.18, successful dependency installation, and model weights loaded, but no more specific network cause. No credentials were read or printed. Retrieval and citations work; provider-backed answer generation remains a limitation. No paid plan, subscription, or service was activated.

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub and authorize the repository you chose above.
2. Choose **Create app**, select the repository, `main` branch, and `app.py` entry point.
3. In advanced settings select **Python 3.11**. Current Streamlit documentation says Community Cloud defaults to 3.12 and supports security-maintained Python releases; the dependencies in this project were tested locally on 3.11.9.
4. In the app's **Secrets** field, paste the TOML below and replace the placeholder in the dashboard only. The placeholder is not a valid credential. Do not commit this text to the repository.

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

   Without `GROQ_API_KEY`, retrieval-only mode remains available. Use a Groq key only if the model is enabled for the account's free access. Check current Groq model availability and account limits; do not enable paid billing. There is no paid fallback.
5. Choose the app visibility you intend. Public visibility means anyone with the URL may use the shared Groq credential and consume its quota. The in-memory request limits reduce accidental overuse but are not authentication or abuse protection.
6. Click **Deploy**. Wait for the build, then test the generated `*.streamlit.app` URL with one synthetic PDF before trying larger documents. The app detects that host and selects cloud limits; the explicit `DEPLOYMENT_MODE` secret also selects them.
7. Read build/runtime logs from the app's menu in Community Cloud. After changes, commit and push to `main`; Streamlit automatically redeploys. Open the app in the Streamlit workspace, choose **Manage app**, and use its reboot control to restart. Manage visibility and delete the app from the same workspace.

Community Cloud is free to use under its terms, but its available CPU/RAM can vary. Streamlit currently documents approximate resource limits of 0.078–2 CPU cores and 690 MB–2.7 GB memory (as of February 2024, subject to change). The Sentence Transformers/PyTorch model is memory-heavy for a small host; the conservative limits do not guarantee that the model and every PDF will fit the instance assigned to an app. Lower cloud limits if the app exceeds its resources. Do not claim this app is deployed until you have launched and tested it yourself.

## Privacy and user isolation

PDF bytes, extracted pages, chunks, indexes, chat history and generated question answers are session-owned in Streamlit state; no shared document cache or persistent database is used. Streamlit can discard session state after a refresh, disconnection, or restart. Uploaded PDFs are sent to the host (your computer for local use, Streamlit's server for cloud use), where extraction, embedding and retrieval run. When Groq is enabled, the user's question and retrieved passages are sent to Groq. Streamlit and Groq have their own data handling and retention policies; review them before uploading sensitive content. ScholarAI does not make a promise about third-party retention or deletion.

Separate `Pipeline` and FAISS objects are created in each Streamlit session. The MiniLM model is shared once per process; access to embedding inference and PDF indexing is serialized for safety. Tests check that independent pipelines and their indexes remain isolated. A two-browser public deployment test remains pending.

## Resource and API controls

Local and cloud limits are independent. See `.env.example` for the complete supported configuration. Local defaults retain support for 100 MB/2,000 pages per PDF. Cloud defaults cap a PDF at 10 MB/150 pages, each session at 3 documents/30 MB/500 selected pages, embedding batches at 16 chunks and encode batch 8, retrieval at four passages, prompt evidence at 8,000 characters, answers at 600 tokens, and question-bank generation at three questions per batch. A session may make 10 generation calls per 10 minutes. A thread-safe process-wide limiter permits 20 calls per minute. LLM timeout defaults to 30 seconds and automatic SDK retries are disabled to avoid repeated quota use. HTTP 429, timeouts and API failures fall back to retrieval-only output.

The process/session limiters reside in memory. They reset when the process restarts and cannot coordinate across multiple server instances; they are not a complete defense for a public app. If public usage is intended, use private access or a separate authenticated architecture before sharing the URL. This prototype does not store or support personal Groq keys.

## Troubleshooting

- **Dependency resolution/build fails:** inspect Community Cloud's build log, ensure the selected Python version is 3.11, and compare it with pinned `requirements.txt`. No OS-level `packages.txt` is currently required. Do not add CUDA packages.
- **NumPy/FAISS import error:** preserve the pinned NumPy 1.26.4 and FAISS CPU versions; check for accidental local package changes and rebuild the Cloud environment after fixing requirements.
- **PyArrow or Streamlit component error:** keep PyArrow 19.0.1 and the exact Streamlit pin; check build logs before changing individual versions.
- **Model download/load failure:** check outbound access and available memory, then inspect the build/runtime log. The model is downloaded from Hugging Face at first use; no model files are committed. The app may require a reboot after a corrected build.
- **Missing/invalid Groq key:** set the key in Cloud Secrets or local `.env`; do not print or commit it. Missing keys give retrieval-only mode. Invalid keys or unavailable models produce a fallback rather than switching providers.
- **Groq HTTP 429/quota exhausted:** wait for the provider's account-specific limit to reset or use retrieval-only. Groq limits vary by account/plan; do not enable paid billing.
- **Memory exhaustion/slow indexing:** use fewer pages via the range controls, reduce the relevant cloud/local document/session limits and embedding batches, or remove other session documents. A `MemoryError` is converted to a readable retry message, but the host can still restart a process that exceeds its hard limit.
- **Large PDF rejected:** check the effective deployment mode and per-PDF size/page limits. Cloud is intentionally much lower than local. Select a page range; the app does not silently index only part of a book.
- **Server restart loses work:** expected for session-only storage. Re-upload the documents; the app does not retain a backup.
- **No text found:** the PDF may be image/scanned; OCR is not included. Password-protected PDFs are not supported.
- **App startup fails:** check the deployment's entry point is `app.py`, the chosen Python version and dependency logs, then reboot after fixing the issue.
