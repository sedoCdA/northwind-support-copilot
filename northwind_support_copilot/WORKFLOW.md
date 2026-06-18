# Northwind Support Copilot - Workflow & Architecture

This document details the complete end-to-end workflow of the Northwind Support Copilot, tracing the data path from initial document ingestion to the final LLM response.

## 1. Overview
The Copilot uses a Retrieval-Augmented Generation (RAG) architecture. It grounds all LLM answers in a curated set of support documents, effectively eliminating hallucinations while providing fast, cited answers.

## 2. Tech Stack

| Component | Library/Tool | Version | Purpose | Why Chosen |
|-----------|--------------|---------|---------|------------|
| **Core App** | Python | 3.10+ | Orchestration | Industry standard for AI |
| **Data Contracts** | Pydantic | ^2.0 | Type validation | Ensures predictable data structures across all components |
| **Embeddings** | sentence-transformers | ^2.2 | Vectorization | Runs locally, free, fast, no API keys needed (`all-MiniLM-L6-v2`) |
| **Vector DB** | ChromaDB | ^0.4 | Semantic search | Lightweight, persistent, Python-native, no separate server needed |
| **LLM** | Groq | ^0.5 | Answer generation | Extremely fast inference (sub-second), LLaMA-3.1 model |

---

## 3. The Pipeline: From Ingestion to Output

### Stage 1: Document Ingestion & Chunking
**Tool/Component:** `chunking.py` (RecursiveChunker)

*   **Process:** Documents (currently mocked as strings, soon to be PDFs/Markdown) are split into logical chunks.
*   **Logic:** The chunker recursively splits by paragraphs, then sentences. It targets ~150-word chunks with a ~50-word overlap to ensure semantic context is not lost at the boundaries.
*   **Feature:** Preserves section headers (e.g., all-caps lines) by prepending them to subsequent chunks.

### Stage 2: Embedding
**Tool/Component:** `SentenceTransformer` (`all-MiniLM-L6-v2`)

*   **Process:** Each text chunk is converted into a high-dimensional vector representation.
*   **Vector Size:** 384 dimensions.
*   **Execution:** Happens entirely locally on the CPU. It takes a few milliseconds per chunk.

### Stage 3: Vector Storage
**Tool/Component:** `ChromaDB` (PersistentClient)

*   **Process:** Vectors and their associated metadata (source document name, chunk index, original text) are saved to `./chroma_db/`.
*   **Optimization:** Before ingestion, the system checks if the collection is already populated. If so, it skips ingestion to save time on restart. A `--reingest` flag can force an update.

### Stage 4: Semantic Retrieval
**Tool/Component:** `ChromaDB` `query()`

*   **Process:** When an agent asks a question, the question is embedded using the exact same local model.
*   **Logic:** ChromaDB performs a cosine similarity search to find the top 3 chunks (configurable via `RETRIEVAL_TOP_K`) that most closely match the question semantically.
*   **Output:** Returns the text of the chunks, the source filenames, and the similarity scores.

### Stage 5: Prompt Assembly & Memory
**Tool/Component:** `conversation.py` (ConversationMemory)

*   **Process:** The system builds the prompt for the LLM.
*   **Context:** It formats the retrieved chunks with explicit source labels (e.g., `[Source: Enterprise_SLA.pdf]`).
*   **Memory:** It appends the last 5 exchanges from the interactive session to allow the LLM to understand follow-up questions (e.g., "What about the other plan?").

### Stage 6: LLM Generation
**Tool/Component:** `Groq API` (`llama-3.1-8b-instant`)

*   **Process:** The assembled prompt is sent to the Groq API.
*   **Parameters:** Temperature is set to 0.2 (low randomness, highly factual). Max tokens are 500.
*   **Constraint:** The System Prompt strictly instructs the model to answer *only* using the provided documents and to cite its sources.

### Stage 7: Citation Verification & Confidence Scoring
**Tool/Component:** `citation_verifier.py` (CitationVerifier)

*   **Process:** The raw LLM response is analyzed using regex to extract all `[filename.pdf]` citations.
*   **Verification:** Extracted citations are cross-referenced against the actual retrieved sources. If the LLM cites a file it wasn't given, it's flagged as a hallucination.
*   **Confidence Logic:**
    *   **HIGH (0.9):** Valid citations cover >50% of the sentences.
    *   **MEDIUM (0.7):** Valid citations present, but coverage is lower.
    *   **LOW (0.4 or 0.3):** Uncertainty phrases detected ("I don't know"), zero valid citations, or hallucinated citations.

### Stage 8: Output Delivery
**Tool/Component:** `copilot_mvp.py` (Interactive Loop)

*   **Process:** The final answer, along with latency metrics, verified citations, and confidence score, is printed to the terminal for the human agent to review.

---

## 4. Data Flow Diagram

```text
[User Question]
       │
       ▼
(Conversation Memory) ───► [Question + History]
                               │
                               ▼
                        (SentenceTransformer)
                               │
                        [384-dim Vector]
                               │
                               ▼
                       (ChromaDB Search) ◄─── (Ingested Document Chunks)
                               │
                               ▼
                       [Top 3 Relevant Chunks]
                               │
                               ▼
                        (Prompt Builder)
                               │
                               ▼
                          (Groq LLM)
                               │
                               ▼
                        [Raw LLM Answer]
                               │
                               ▼
                      (Citation Verifier) ──► [Confidence Score & Validation]
                               │
                               ▼
                      [Final Output to Agent]
```

## 5. Configuration Reference (.env)
*   `GROQ_API_KEY`: Authentication for Groq LLM (Required)
*   `EMBEDDING_MODEL`: Local model to use (Default: `all-MiniLM-L6-v2`)
*   `LLM_MODEL`: Groq model ID (Default: `llama-3.1-8b-instant`)
*   `CHROMA_DB_PATH`: Where vector DB saves (Default: `./chroma_db`)
*   `RETRIEVAL_TOP_K`: Chunks fetched per query (Default: `3`)
*   `LLM_TEMPERATURE`: LLM creativity (Default: `0.2`)
