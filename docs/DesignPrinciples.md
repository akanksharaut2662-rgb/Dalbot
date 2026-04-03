# Design Principles

This document explains how design principles are applied throughout the Dalhousie AI Chatbot (DalBot) project, supported by DesigniteP (DPy) code quality metrics.

---

## 1. Separation of Concerns

The project is divided into clearly separated layers, each with a single responsibility:

| Layer | Package | Responsibility |
|-------|---------|----------------|
| **Presentation** | `frontend/` | User interface (Next.js + MUI) |
| **API** | `app_api/` | HTTP routing, request validation, response formatting |
| **LLM** | `llm/` | LLM communication and prompt construction |
| **RAG** | `rag/` | Semantic search and text embeddings |
| **Agent** | `agent/` | Chat orchestration (builds replies using RAG + LLM) |
| **Data Collection** | `data_collector/` | Web crawling, file download, text extraction, storage |
| **Persistence** | `database/` | MySQL connection and schema management |

Each layer communicates only with its immediate neighbor. No layer bypasses another.

**Example:**
The chat flow follows a strict chain:

```
Frontend (ChatLayout.js)
  -> Next.js API route (frontend/src/app/api/chat/route.js)
    -> FastAPI endpoint (app_api/routes/chat.py)
      -> Chat engine (agent/chat_engine.py)
        -> Semantic search (rag/search_service.py)
          -> Database (database/connection.py)
```

---

## 2. Single Responsibility Principle (SRP)

Each module handles exactly one concern. This is validated by the LCOM (Lack of Cohesion of Methods) metric from DesigniteP. LCOM ranges from 0 (perfect cohesion, all methods work together) to 1 (no cohesion, methods are unrelated). Values ≤ 0.33 are considered good.

### LLM Layer (`llm/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `client.py` | Sends prompts to Ollama and returns the response | 0.0 |
| `prompt_builder.py` | Constructs the LLM prompt from query + context | 0.0 |

- `client.py` contains only one function (`generate_answer`) with **LCOM = 0.0**, confirming it does exactly one thing: communicate with the Ollama API.
- `prompt_builder.py` contains only `build_prompt()` with **LCOM = 0.0**, strictly responsible for formatting the prompt string.

### RAG Layer (`rag/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `search_service.py` | Searches content chunks (keyword + vector scoring) | 0.04 |
| `embeddings_service.py` | Generates text embeddings using sentence-transformers | 0.25 |

- `search_service.py` has **LCOM = 0.04**: all methods (`_keyword_score`, `_cosine_similarity`, `_vector_search`, `_safe_vector_search`, `_infer_category`, `search`, and supporting helpers) contribute to the single `search()` function.
- `embeddings_service.py` has **LCOM = 0.25**: the two public methods (`get_embedding`, `embeddings_available`) both operate on the same singleton model instance.

### Agent Layer (`agent/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `chat_engine.py` | Orchestrates chat replies (build context, format sources, call LLM, clarifications) | 0.6 |

- `chat_engine.py` has **LCOM = 0.6**: the module has grown to include broad-query detection, follow-up option generation, DalOnline navigation matching, and LLM-based clarification — all orchestrated through `get_reply()`. The elevated LCOM reflects the number of independent concern groups (clarification, navigation, search, formatting) that converge in the single orchestrator function. Further decomposition was considered but deferred because all methods are private helpers that exclusively serve `get_reply()` and splitting them into separate modules would fragment the reply-building flow.

### API Layer (`app_api/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `routes/chat.py` | `/chat` endpoint and navigation matching | 0.0 |
| `routes/crawler.py` | `/crawler` endpoints and background scraping task | 0.68 |
| `routes/support.py` | `/support` endpoint (contact directory) | 0.0 |
| `routes/suggestions.py` | `/suggestions` endpoint (follow-up questions) | 0.0 |
| `core/utils.py` | Text chunking and DB save utilities | 0.2 |
| `jobs/scheduler.py` | Weekly automated job scheduling | 0.0 |

Each API module is registered as a separate FastAPI router with its own prefix. Adding a new feature only requires creating a new router file and registering it in `api/main.py`. Existing routers remain untouched.

### Data Collector Layer (`data_collector/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `crawler/site_crawler.py` | Crawls Dalhousie pages and collects links | 0.5 |
| `persistence/page_storage.py` | Stores page data into MySQL | 0.29 |
| `persistence/file_storage.py` | Saves processed files and chunks to the database | 0.0 |
| `file_processing/downloader.py` | Downloads files from URLs to local disk | 0.0 |
| `file_processing/extractor.py` | Extracts text from PDFs and DOCX files | 0.0 |
| `file_processing/cleaner.py` | Cleans extracted text (whitespace, formatting) | 0.0 |
| `file_processing/chunker.py` | Splits text into word-based chunks | 1.0 |
| `pipelines/file_pipeline.py` | Orchestrates: download -> extract -> clean -> store | 0.0 |

The file processing pipeline demonstrates SRP clearly. Each step is an isolated module:

```python
# file_pipeline.py - each step delegates to a single-responsibility module
local_path = download(url)           # file_processing/downloader.py
extracted_text = extract_text(path)  # file_processing/extractor.py
extracted_text = clean_text(text)    # file_processing/cleaner.py
save_to_database(...)               # persistence/file_storage.py
```

### Database Layer (`database/`)

| Module | Responsibility | LCOM |
|--------|---------------|------|
| `connection.py` | Centralised database connection factory | 0.0 |

---

## 3. Open/Closed Principle (OCP)

The system is designed so that new features can be added without modifying existing code.

**Example 1: Adding New API Endpoints**

The FastAPI application uses a router-based architecture. Each feature is a separate router registered in `api/main.py`:

```python
# api/main.py
app.include_router(crawler_router)   # app_api/routes/crawler.py
app.include_router(support_router)   # app_api/routes/support.py
app.include_router(chat_router)      # app_api/routes/chat.py
app.include_router(suggestions_router)  # app_api/routes/suggestions.py
```

Adding a new feature (e.g., an analytics endpoint) only requires:
1. Creating `app_api/routes/analytics.py` with a new `APIRouter`
2. Adding `app.include_router(analytics_router)` in `main.py`

No existing router code is modified.

**Example 2: Search Strategy (Vector vs Keyword)**

`rag/search_service.py` uses a strategy pattern for search. The `search()` function first attempts vector search; if unavailable, it falls back to keyword search:

```python
# rag/search_service.py
def search(query, top_k=5, category_filter=None):
    sources = get_sources_with_urls()
    vector_results = _safe_vector_search(query, top_k, category_filter, sources)
    if vector_results:
        return vector_results
    # Fall back to keyword search
    ...
```

A new search strategy (e.g., BM25, hybrid) can be added as another function without changing the existing `_vector_search()` or `_keyword_score()` implementations.

**Example 3: LLM with Fallback**

`agent/chat_engine.py` uses the LLM for answer generation but falls back to extracting the top chunk if the LLM is unavailable:

```python
# agent/chat_engine.py
try:
    prompt = build_prompt(query, [context])
    answer_text = generate_answer(prompt)
except Exception:
    answer_text = _extract_answer_from_top_chunk(results)
```

This design allows swapping in a different LLM provider (e.g., OpenAI, HuggingFace) by only changing `llm/client.py`, without modifying `chat_engine.py`.

---

## 4. Dependency Inversion Principle (DIP)

Higher-level modules depend on abstractions rather than concrete implementations.

**Example 1: Database Access**

All modules that need database access import the `get_connection()` function from `database/connection.py` rather than creating connections directly:

```python
# database/connection.py - centralised abstraction
def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
```

Used by: `app_api/core/utils.py`, `app_api/routes/crawler.py`, `rag/search_service.py`, `data_collector/persistence/file_storage.py`, and all scripts. If the database changes (e.g., PostgreSQL), only `connection.py` needs to be updated.

**Example 2: Embedding Provider**

`rag/search_service.py` does not import `sentence_transformers` directly. Instead, it calls `rag/embeddings_service.py`:

```python
# rag/search_service.py
from rag.embeddings_service import get_embedding, embeddings_available
```

If the embedding model changes (e.g., to OpenAI embeddings), only `embeddings_service.py` needs to update. The search module is unaffected.

**Example 3: LLM Provider**

`agent/chat_engine.py` and `app_api/routes/suggestions.py` do not know about Ollama directly. They call `generate_answer()` from `llm/client.py`:

```python
# agent/chat_engine.py
from llm.client import generate_answer
```

The LLM provider (Ollama, OpenAI, local model) can be swapped by changing only `llm/client.py`.

---

## 5. Interface Segregation

The API is split into focused routers, each exposing only the endpoints relevant to its domain:

| Router | Prefix | Endpoints |
|--------|--------|-----------|
| `routes/chat.py` | `/chat` | `POST /chat` |
| `routes/crawler.py` | `/crawler` | `POST /crawler/scrape`, `GET /crawler/jobs`, `GET /crawler/stats`, etc. |
| `routes/support.py` | `/support` | `GET /support` |
| `routes/suggestions.py` | `/suggestions` | `POST /suggestions` |

Clients (frontend, browser extension) only interact with the endpoints they need. The browser extension calls only `/chat`, while the admin dashboard uses `/crawler` endpoints. Neither is forced to depend on the other's interface.

---

## 6. LCOM Metrics Summary (All Production Modules)

The table below shows LCOM for all production modules. Lower LCOM means higher cohesion (methods within the module work together towards a single purpose).

| Module | Package | LCOM | Interpretation |
|--------|---------|------|----------------|
| `prompt_builder.py` | llm | 0.0 | Single method, perfectly cohesive |
| `client.py` | llm | 0.0 | Single responsibility: LLM communication |
| `search_service.py` | rag | 0.04 | Near-perfect: all methods contribute to `search()` |
| `embeddings_service.py` | rag | 0.25 | Good: model loading + embedding generation share state |
| `routes/chat.py` | app_api | 0.0 | Focused on chat endpoint |
| `routes/support.py` | app_api | 0.0 | Single endpoint module |
| `routes/suggestions.py` | app_api | 0.0 | Single endpoint module |
| `jobs/scheduler.py` | app_api | 0.0 | Single concern: cron scheduling |
| `core/utils.py` | app_api | 0.2 | Good: both utilities support file persistence |
| `connection.py` | database | 0.0 | Single function: connection factory |
| `downloader.py` | data_collector.file_processing | 0.0 | Downloads files only |
| `cleaner.py` | data_collector.file_processing | 0.0 | Cleans text only |
| `extractor.py` | data_collector.file_processing | 0.0 | Extracts text from documents only |
| `file_storage.py` | data_collector.persistence | 0.0 | Saves file records to database |
| `file_pipeline.py` | data_collector.pipelines | 0.0 | Orchestrates file processing |
| `page_storage.py` | data_collector.persistence | **0.29** | Acceptable: import + store share DB logic |
| `site_crawler.py` | data_collector.crawler | **0.5** | Complex crawling with URL management |
| `chat_engine.py` | agent | **0.6** | Orchestrator: reply-building converges many helpers |
| `routes/crawler.py` | app_api | **0.68** | Multiple independent admin endpoints |
| `chunker.py` | data_collector.file_processing | **1.0** | Two independent functions (chunk + token count) |

**Key Metric:**  
- **LCOM (Lack of Cohesion of Methods):** Ranges from 0 (perfect cohesion) to 1 (no cohesion). Values ≤ 0.33 are considered good.  

### 15 out of 20 production modules have LCOM ≤ 0.33, indicating strong cohesion across the codebase.

---

## 7. Summary

| Principle | How It Is Applied | Evidence |
|-----------|-------------------|----------|
| Separation of Concerns | Seven independent layers (frontend, API, LLM, RAG, agent, data collector, database) | Project structure and package layout |
| Single Responsibility | Each module handles one concern | 15/20 modules have LCOM ≤ 0.33 |
| Open/Closed | Router-based API, strategy-based search, pluggable LLM | `api/main.py`, `rag/search_service.py`, `llm/client.py` |
| Dependency Inversion | Centralised `get_connection()`, abstracted embedding and LLM providers | `connection.py`, `embeddings_service.py`, `llm/client.py` |
| Interface Segregation | Separate API routers per domain | 4 independent routers with distinct prefixes |
