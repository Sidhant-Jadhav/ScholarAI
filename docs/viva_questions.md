# Viva preparation: 30 questions and answers

1. **What problem does ScholarAI solve?** It helps students find source material in academic PDFs and organize grounded study answers.
2. **What is an LLM?** A large language model predicts and generates text based on patterns learned from training data.
3. **What is RAG?** Retrieval-augmented generation searches an external knowledge collection and gives selected passages to a language model before it answers.
4. **Why use RAG here?** It can tie an answer to a student's own textbook rather than relying only on general model memory.
5. **How is RAG different from fine-tuning?** RAG supplies current/reference text at request time; fine-tuning changes model weights using training examples.
6. **How are PDFs read?** PyMuPDF extracts selectable text page by page and records the PDF page number.
7. **What is tokenization?** It converts text into model vocabulary units used to measure model input length.
8. **Why chunk text?** Smaller passages fit embedding/context limits and allow precise retrieval.
9. **Why overlap chunks?** Repeated tokens preserve context when a definition or explanation crosses a boundary.
10. **What is an embedding?** A vector representation of text intended to place semantically related text near one another.
11. **What does embedding dimension mean?** The number of numeric coordinates in each vector; MiniLM's model reports this at runtime.
12. **What is semantic search?** Searching by vector similarity so related meaning can match even when exact words differ.
13. **What is cosine similarity?** A comparison of the angle between two vectors; normalized vectors can use inner product to obtain it.
14. **What is FAISS?** A library for efficient similarity search over dense vectors.
15. **What is an index?** A data structure that organizes vectors so nearest matches can be found efficiently.
16. **What is top-k?** The k highest-scoring passages returned for a query.
17. **What is context construction?** Formatting the selected passages and their source IDs for the model prompt.
18. **What is prompt engineering?** Writing system/user instructions and context to constrain model behavior.
19. **What is an API?** A defined interface through which one program requests a service from another.
20. **Why keep an API key out of source code?** Source can be copied/shared; a leaked key can be misused. Use `.env` locally or Streamlit Secrets in cloud.
21. **What is Groq used for?** Optional hosted inference for OpenAI's gpt-oss-20b using Groq's OpenAI-compatible endpoint.
22. **What is gpt-oss-20b?** OpenAI's open-weight model with about 20 billion total parameters; in this project it is served by Groq.
23. **What is a hallucination?** A plausible-sounding answer that is unsupported or incorrect.
24. **Does RAG eliminate hallucinations?** No. It supplies evidence, but retrieval, reasoning, and citation errors remain possible.
25. **How are citations checked?** The app verifies that cited `[S#]` IDs belong to the passages retrieved for that answer.
26. **What does citation validation not prove?** It does not prove that the answer's claim is correctly supported; the student checks the excerpt.
27. **Why use Streamlit?** It provides a Python-first way to build an interactive web UI without a separate frontend stack.
28. **What is session state?** Streamlit's per-user-session storage used here to keep documents, indexes, and chat during interaction.
29. **What happens when Groq is unavailable?** The app shows relevant passages as retrieval-only material; it does not call a paid fallback.
30. **What are the main limitations?** Scanned PDFs, imperfect retrieval/citations, regex question parsing, free-tier limits, and no full-book summarization.

## Five-minute demonstration script

1. **0:00–0:30 — Problem:** Explain that students need answers grounded in their prescribed documents and page references.
2. **0:30–1:00 — Architecture:** Show Dashboard and Developer Mode. Name extraction, chunks, embeddings, FAISS, retrieval, and optional generation.
3. **1:00–2:00 — Upload:** In Document Manager, upload `sample_data/sample_reference.pdf` and `sample_data/sample_question_bank.pdf`; set the roles to Reference Textbook and Question Bank.
4. **2:00–3:00 — Ask:** In Ask AI, select only the sample reference and ask “What information can be in a packet header?” Expand the cited page excerpt. With no Groq key, point out the retrieval-only label.
5. **3:00–4:00 — Question bank:** Select Module 1, choose a question, generate a response, and inspect the textbook source. Download the Markdown output.
6. **4:00–4:30 — Summarize:** Summarize the routing topic or page 2 and inspect source metadata.
7. **4:30–5:00 — Limits:** State that scans need OCR, citation checks only check IDs, and the student must verify each answer against the referenced page.
