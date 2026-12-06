# ScholarAI – Academic Project Report

## 1. Abstract

ScholarAI is a prototype academic assistant for searching student-provided PDFs. It extracts text with page metadata, makes overlapping chunks, encodes them with a local sentence embedding model, retrieves selected reference passages with FAISS, and optionally drafts an answer through OpenAI gpt-oss-20b hosted by Groq. When the API is not configured, the application returns relevant passages in retrieval-only mode. A question-bank parser and topic/page summarizer support exam preparation. The project emphasizes explainability and explicitly reports the limitations of retrieval and automated citation checks.

## 2. Introduction

Students often search long course notes, question banks, and textbooks manually. General chatbots can provide answers that are not aligned with a prescribed source. Retrieval-augmented generation (RAG) combines document retrieval with language generation so that the user can inspect which passages informed an answer.

## 3. Problem statement

Students spend time locating syllabus-specific explanations and organizing exam answers from multiple PDFs. A useful assistant should search their chosen source documents and show where supporting passages came from, while declining to invent answers when the selected files do not contain sufficient evidence.

## 4. Existing system

Manual PDF searching, keyword search, and general-purpose chatbots are common approaches. Keyword search can miss semantically related wording, while a general model can answer from its training data rather than a student's textbook. ScholarAI adds semantic retrieval and source inspection; it does not claim that these weaknesses are completely eliminated.

## 5. Proposed system

The proposed system uses local extraction, chunking, embeddings, and vector search. A student chooses source documents. The system retrieves a small number of matching passages, assigns local source IDs, and either calls a configured Groq endpoint or displays the passages as retrieval-only evidence.

## 6. Objectives

- Upload multiple academic PDFs and classify their roles.
- Preserve PDF page and document metadata through retrieval.
- Demonstrate local embeddings and FAISS semantic search.
- Ground optional generated answers in selected references and validate citation IDs.
- Parse question-bank modules, numbers, continuation lines, and marks.
- Summarize topics and page ranges.
- Explain system stages in a Developer Mode and learning guide.

## 7. Target users

College/university students, teachers, researchers, and people studying lengthy text-based academic PDFs.

## 8. Functional requirements

The prototype supports multi-file PDF upload, role assignment, per-document indexing and removal, reference selection, chat-style Q&A, multiple answer styles, question-bank selection/editing, module filtering, marks-aware answer prompts, topic and page-range summaries, source excerpts, and Markdown answer download. Retrieval-only mode works without an API key.

## 9. Non-functional requirements

The prototype prioritizes zero additional service cost, CPU-first local processing, bounded upload/page sizes, session-level document isolation, readable modular code, reproducible Python dependencies, and honest failure messages. Cloud use sends processing to a remote app server; an enabled Groq provider also receives the question and retrieved excerpts.

## 10. Hardware and software requirements

Python 3.11, Windows/macOS/Linux, an internet connection for initial dependency/model installation, and a CPU suitable for Sentence Transformers. A GPU is not required. No Ollama model is downloaded. The actual minimum RAM and performance should be measured on the student's target laptop; no benchmark is claimed until measured.

## 11. System architecture

See [architecture.md](architecture.md). The Streamlit interface calls a separate `Pipeline`. The pipeline connects PyMuPDF, a tokenizer-aware chunker, Sentence Transformers, per-document FAISS indexes, retrieval, the Groq adapter, and citation validation. The question-bank parser and summarizer are separate modules.

## 12. Methodology

1. Extract each PDF page separately and record its one-based PDF page number.
2. Split page text into configurable chunks of about 200 tokenizer tokens with 35-token overlap.
3. Encode chunks with `sentence-transformers/all-MiniLM-L6-v2`, normalize vectors, and index using FAISS inner product.
4. Encode each question and search only selected document indexes.
5. Build a prompt with the retrieved text marked as untrusted and source IDs such as `[S1]`.
6. Generate only if a Groq key is configured; otherwise return explicit retrieval-only output.
7. Check generated source IDs against the sources in the current retrieval.

## 13. AI techniques used

The system uses dense text embeddings, cosine similarity through normalized inner product, top-k retrieval, prompt construction, and optional language-model generation. The question bank currently uses deterministic regular expressions rather than an LLM. There is no fine-tuning or paid embedding API.

## 14. RAG algorithm

Let `E(d_i)` be the normalized embedding for chunk `d_i`, and `E(q)` the normalized query vector. FAISS returns the top-k chunks ranked by `E(q) · E(d_i)`. The system passes only these selected chunks to the model and displays the same chunks to the student. Selected-document filtering happens before search by selecting the relevant per-document indexes.

## 15. Implementation details

`rag/pdf_processor.py` extracts pages; `rag/text_chunker.py` uses the embedding tokenizer; `rag/embeddings.py` caches a CPU Sentence Transformer; `rag/vector_store.py` manages per-document FAISS indexes; `rag/pipeline.py` orchestrates ingestion and Q&A; `rag/llm.py` calls Groq through its OpenAI-compatible API; `rag/citations.py` validates source identifiers; `rag/question_bank.py` extracts questions; `rag/summarizer.py` handles topical and page-range scopes; `app.py` presents the Streamlit interface. Full file descriptions are in the learning guide.

## 16. Testing and evaluation

Automated tests use synthetic PDFs, a tiny deterministic test tokenizer, a real FAISS CPU index where installed, and mocked chat completions. They do not call paid or live services. The sample evaluation file has three answerable questions and one unanswerable question. Hit@K is reported only when the evaluation runner has actually executed. See [test_cases.md](test_cases.md) for observed results and manual checks.

## 17. Results

Results are intentionally left as observations from the current test run in `test_cases.md` and `PROJECT_PLAN.md`. No response-accuracy percentage, speed, or memory figure is asserted before measurement. The free Groq API has not been tested unless a key is configured and an actual call is recorded.

## 18. Advantages

- Displays source excerpts and PDF page references for independent checking.
- Runs extraction, embeddings, and retrieval locally.
- Keeps question banks separate from default evidence sources.
- Offers an offline/retrieval-only path without an API key.
- Uses small explicit modules suitable for learning and future changes.

## 19. Limitations

Scanned PDFs need OCR; page numbers are PDF page numbers and may differ from printed page labels; regex parsing can miss unusual layouts; retrieval can return irrelevant passages; citation-ID validation does not validate the truth of each claim; free API limits may change or differ by account; Streamlit free cloud resources are limited; full-book hierarchical summarization is not implemented; and session memory is not persistent storage.

## 20. Future scope

Evaluate a lightweight ONNX embedding backend, build a larger human-labeled retrieval/answer evaluation set, improve table and question parsing, add hierarchical full-book summaries, add stronger claim-to-evidence checks, export PDF study notes, add per-session retention controls, and deploy only after privacy and load testing.

## 21. Conclusion

ScholarAI demonstrates the core RAG stages in a student-facing prototype while keeping the processing path visible. It gives the student direct access to retrieved text, separates reference sources from question banks, and avoids paid services by default. Answers still require human verification against cited pages.

## 22. References

1. Lewis et al., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” NeurIPS 2020, https://arxiv.org/abs/2005.11401.
2. OpenAI, “gpt-oss-20b model,” https://developers.openai.com/api/docs/models/gpt-oss-20b.
3. Groq, “OpenAI Compatibility,” https://console.groq.com/docs/openai.
4. Groq, “GPT-OSS 20B Model,” https://console.groq.com/docs/model/openai/gpt-oss-20b.
5. PyMuPDF documentation, https://pymupdf.readthedocs.io/.
6. Sentence Transformers documentation, https://sbert.net/.
7. FAISS documentation, https://faiss.ai/.
8. Streamlit documentation, https://docs.streamlit.io/.
9. Python documentation, https://docs.python.org/3.11/.
