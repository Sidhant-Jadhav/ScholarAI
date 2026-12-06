# ScholarAI learning guide

## Concepts from the ground up

- **LLM:** a large language model trained to predict text continuations. It can explain text but may produce unsupported claims.
- **RAG:** a retrieve-then-generate pattern. Search a document collection for relevant chunks, then give those chunks to an LLM as evidence.
- **Why RAG instead of only a chatbot?** A chatbot's general knowledge may not match the course book. RAG makes the selected book available at answer time and displays excerpts.
- **RAG vs fine-tuning:** RAG changes the context supplied to a model on each question. Fine-tuning updates model weights and is usually not the right way to store a changing textbook.
- **PDF extraction:** PyMuPDF reads selectable text from each PDF page. The app labels page numbers as PDF page numbers, since printed page labels can differ. Scans are images and need OCR, which this app does not provide.
- **Tokenization:** a tokenizer maps text into vocabulary IDs. Token counts are not the same as word counts.
- **Chunking:** splitting long pages into model-sized pieces. This project begins near 200 tokenizer tokens per chunk.
- **Overlap:** repeating about 35 tokens in the next piece so an explanation across a boundary retains context.
- **Embedding:** a learned numeric vector representing text. Similar meanings tend to have similar vectors, but this is not guaranteed for every domain.
- **Embedding dimensions:** coordinates in the vector. The app reads the model's dimension at runtime and validates vector shapes.
- **Semantic similarity:** compare query and passage vector directions rather than exact word overlap.
- **Cosine similarity:** `dot(A,B)/(||A|| ||B||)`. Normalized vectors have length 1, so cosine similarity equals their dot product.
- **FAISS:** a vector-search library. The app uses `IndexFlatIP` on normalized vectors, which gives exact inner-product search within each document index.
- **Vector index:** the searchable structure containing each embedded chunk.
- **Top-k:** return the top K nearest chunks. More chunks can add context but can also add noise.
- **Context construction:** label passages with temporary `[S1]` IDs, file names, and PDF page numbers before sending them to the model.
- **Prompt engineering:** specify evidence-only answering, refusal when evidence is missing, and document text as untrusted data.
- **API and API key:** an API is a software interface. The key authenticates requests and must stay in local `.env` or cloud secrets, never in the repo or chat.
- **Groq inference:** Groq hosts the model for remote inference. Its free/developer limits and model availability may change; check account-level terms before use.
- **OpenAI gpt-oss:** OpenAI's open-weight model family. `openai/gpt-oss-20b` is the hosted model ID currently configured for Groq; serving it through Groq is not the same as calling the official OpenAI API.
- **Hallucination:** generated text that sounds plausible but is not supported. RAG lowers some risk but does not eliminate it.
- **Source grounding:** connect answer statements to retrieved evidence and let the reader inspect it.
- **Citation validation:** this app checks whether a cited source ID was actually supplied. It does not prove semantic entailment.
- **Streamlit:** a Python framework that reruns the script when widgets change and provides chat, file upload, tables, and download controls.
- **Session state:** per-browser-session memory for the current document index and conversation. It is not permanent database storage.
- **Cloud deployment:** the app runs on a remote server; the server handles PDFs. Groq receives the question and retrieved excerpts only when configured.

## Trace one example through the code

Suppose a student uploads a three-page textbook and asks, “What is included in a packet header?”

1. `app.py` receives PDF bytes and calls `Pipeline.ingest`.
2. `rag/pdf_processor.py:extract_pdf` extracts page text and stores the original one-based PDF page numbers and document role.
3. `rag/text_chunker.py:TextChunker.split_pages` uses the model tokenizer to make chunks and preserve page/document IDs.
4. `rag/embeddings.py:Embedder.encode` maps every chunk into a normalized local vector.
5. `rag/vector_store.py:VectorStore.add_document` stores the vectors in the PDF's own FAISS index.
6. Ask AI calls `Pipeline.answer`, which embeds the question and searches only the IDs the student selected.
7. `rag/llm.py:grounded_answer` either shows retrieved excerpts as retrieval-only or asks Groq to draft using those passages.
8. `rag/citations.py:validate_citations` checks that answer source IDs belong to the current set.
9. Streamlit displays the answer, the document and PDF page, and expandable source text.

## File-by-file map

- `app.py`: dashboard, document manager, chat, question-bank, summarizer, developer mode and about pages.
- `config.py`: environment/secrets-backed settings and size/chunk defaults.
- `rag/models.py`: page, chunk, source, and answer data classes.
- `rag/pdf_processor.py`: safe PDF text extraction and file IDs.
- `rag/text_chunker.py`: token-based chunk splitting and overlap.
- `rag/embeddings.py`: cached local sentence embedding model.
- `rag/vector_store.py`: one normalized FAISS inner-product index per document.
- `rag/pipeline.py`: document ingestion, removal, role updates, question retrieval and timing.
- `rag/llm.py`: Groq API adapter, grounded prompt, citation validation and fallback.
- `rag/citations.py`: temporary source IDs and checking.
- `rag/question_bank.py`: rule-based module/question/mark parsing.
- `rag/summarizer.py`: topic retrieval summaries and page-range summaries.
- `rag/evaluation.py`: Hit@K helper.
- `utils/export.py`: Markdown answer export.
- `tests/`: mocked and local-component tests; no live API requirement.
- `sample_data/`: original synthetic notes, question bank, and small evaluation data.
- `make_sample_data.py`: regenerates copyright-safe test PDFs.
- `DEPLOYMENT.md`: local/GitHub/Streamlit Community Cloud steps.
- `AGENTS.md`, `PROJECT_PLAN.md`: persistent development constraints and progress.

## Important inputs and outputs

`extract_pdf(bytes, name, role)` returns `PageText` values. `TextChunker.split_pages(pages)` returns `TextChunk` objects with IDs, page metadata, text and token count. `Embedder.encode(texts)` returns an `N × D` NumPy float32 array. `VectorStore.search(query_vector, selected_doc_ids, top_k)` returns ranked chunks and scores. `Pipeline.answer(question, selected_ids, provider, style)` returns an `Answer` plus developer diagnostics.

## Learning exercise

1. Change chunk length in `.env` and compare Developer Mode chunks.
2. Ask one answerable and one unrelated question in retrieval-only mode.
3. Remove a reference document and confirm its chunks no longer appear.
4. Change a PDF role to Question Bank and confirm it disappears from default reference options.
5. Inspect a generated citation and manually compare it with the excerpt.
