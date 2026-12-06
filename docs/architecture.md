# ScholarAI architecture and workflows

## System architecture

```mermaid
flowchart TB
  Browser[Student browser]
  Browser --> Streamlit[Streamlit app]
  Streamlit --> Session[Session-local Pipeline]
  Session --> Extract[PyMuPDF page extraction]
  Extract --> Chunk[Token-aware chunker]
  Chunk --> Embed[Sentence Transformer on CPU]
  Embed --> FAISS[One FAISS inner-product index per document]
  Streamlit --> Select[Selected document IDs]
  Select --> Retrieve[Filtered semantic retrieval]
  FAISS --> Retrieve
  Retrieve --> Prompt[Grounded prompt with source IDs]
  Prompt --> Provider{Groq key configured?}
  Provider -->|Yes| Groq[OpenAI gpt-oss-20b on Groq]
  Provider -->|No/failure| Fallback[Retrieval-only excerpts]
  Groq --> Validate[Citation ID validation]
  Validate --> Display[Answer plus source excerpts]
  Fallback --> Display
```

## RAG workflow

```mermaid
sequenceDiagram
  participant U as Student
  participant A as Streamlit
  participant E as Local embedder
  participant F as FAISS indexes
  participant G as Optional Groq API
  U->>A: Ask about selected references
  A->>E: Encode question
  E-->>A: Normalized query vector
  A->>F: Search only selected document indexes
  F-->>A: Top-k chunks and PDF metadata
  A->>G: Question plus untrusted retrieved excerpts (if configured)
  G-->>A: Draft with [S#] citations
  A->>A: Validate citation IDs against this retrieval
  A-->>U: Answer or retrieval-only excerpts, plus pages
```

## Data flow

```mermaid
flowchart LR
  PDF[PDF bytes in upload session] --> Pages[Text and one-based PDF page metadata]
  Pages --> Chunks[Overlapping token chunks]
  Chunks --> Vectors[Normalized float32 vectors]
  Vectors --> Index[FAISS per document]
  Question[Question] --> QVec[Query vector]
  QVec --> Index
  Index --> Sources[Retrieved chunks + source IDs]
  Sources --> Output[Grounded text and expandable excerpts]
  Meta[Document ID, name, role, page, chunk ID] --> Chunks
  Meta --> Sources
```

## Question-bank processing

```mermaid
flowchart TD
  QB[Question-bank PDF] --> Extract[Extract page text]
  Extract --> Parse[Detect module, numbered question, continuation, marks]
  Parse --> Review[Student reviews/edits extracted rows]
  Review --> Choose[Select module/questions]
  Choose --> Query[For each question, embed and retrieve fresh textbook passages]
  Refs[Selected reference indexes] --> Query
  Query --> LLM[Optional grounded answer by marks]
  Query --> Fallback[Retrieved excerpts if no API]
  LLM --> Sources[Display source names, PDF pages, excerpts]
  Fallback --> Sources
  Sources --> Export[Markdown download]
```

## User interaction sequence

```mermaid
sequenceDiagram
  actor Student
  participant UI as ScholarAI
  participant RAG as Local RAG pipeline
  Student->>UI: Upload textbook and question bank
  UI->>RAG: Extract pages, chunk, embed and index
  RAG-->>UI: Document status and chunk counts
  Student->>UI: Assign roles; choose module/questions
  UI->>RAG: Submit selected question and reference IDs
  RAG-->>UI: Retrieved evidence and optional answer
  UI-->>Student: Answer, validated sources, download
```

## Trust and isolation

Indexes and extracted text live in Streamlit session state. Question banks are excluded from reference choices by default. Retrieved PDF excerpts are framed as untrusted data and JSON-escaped before prompt construction. This reduces prompt-injection risk but cannot guarantee the model will ignore every malicious document instruction. Citation validation checks only whether a source ID was among the retrieved chunks; students must inspect the excerpt.
