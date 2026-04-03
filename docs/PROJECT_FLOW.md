# Dalhousie University AI Chatbot – Project Flow

This document describes the **entry points**, **data flow**, and **dependency hierarchy** of the project using only files that are actually used in the running system.

---

## 1. Entry Points

| Entry Point | How to Run | Purpose |
|-------------|------------|---------|
| **Backend API** | `uvicorn api.main:app --reload --port 8000` | FastAPI server: chat, crawler, support, file upload |
| **Frontend** | `cd frontend && npm run dev` | Next.js app; chat UI and proxy to backend |
| **Data pipeline (files)** | `python data_collector/run_pipeline.py` | Process file links from JSON; download, extract, clean, store |
| **Backfill page chunks** | `python scripts/backfill_page_chunks.py` | Build `content_chunks` from `pages.cleaned_text` for search |
| **Backfill embeddings** | `python scripts/backfill_embeddings.py` | Fill `content_chunks.embedding_json` for vector search |
| **Import JSON + chunk pages** | `python scripts/import_json_and_chunk_pages.py` | Import page JSON into DB and create page chunks |

---

## 2. High-Level Architecture

```
+------------------+     +------------------+     +------------------+
|   FRONTEND       |     |   BACKEND API    |     |   DATA LAYER     |
|   (Next.js)      |---->|   (FastAPI)      |---->|   (MySQL + JSON) |
+------------------+     +------------------+     +------------------+
        |                         |                         |
        |                         v                         v
        |                 +------------------+     +------------------+
        |                 |   AGENT (AI)     |     |   DATA COLLECTOR |
        |                 |   Chat + Search  |     |   Crawler + Files|
        +-----------------+------------------+     +------------------+
                                  |                         |
                                  v                         v
                         rag/search_service      data_collector/crawler
                         rag/embeddings_service   data_collector/file_processing
                         llm/client              data_collector/persistence
```

---

## 3. Section A – Frontend (Next.js)

**Entry:** `frontend/src/app/layout.js` (root) -> `frontend/src/app/page.js` (home)

```
layout.js
  └── ThemeRegistry.js
        └── (children)

page.js
  └── ChatLayout.js
        ├── GET/POST /api/chat        -> Backend POST /chat
        └── GET/POST /api/dal-info    -> Backend /crawler/scrape, /crawler/jobs, /crawler/stats
```

**Used files:**

| File | Role |
|------|------|
| `frontend/src/app/layout.js` | Root layout; wraps app in ThemeRegistry |
| `frontend/src/app/page.js` | Home page; renders ChatLayout |
| `frontend/src/components/ThemeRegistry.js` | MUI theme provider |
| `frontend/src/components/ChatLayout.js` | Chat UI; calls `/api/chat` and `/api/dal-info` |
| `frontend/src/app/api/chat/route.js` | Next.js API route; proxies to FastAPI `POST /chat` |
| `frontend/src/app/api/dal-info/route.js` | Next.js API route; proxies to FastAPI `/crawler/*` |

---

## 4. Section B – Backend API (FastAPI)

**Entry:** `api/main.py` (run via uvicorn)

```
api/main.py
  ├── app_api/core/models.py       (FileData, FileChunk)
  ├── app_api/core/utils.py        (chunk_text, save_file_to_db)
  ├── app_api/routes/crawler.py    (router /crawler)
  ├── app_api/routes/support.py    (router /support)
  ├── app_api/routes/chat.py       (router /chat)
  ├── app_api/routes/suggestions.py (router /suggestions)
  └── app_api/jobs/scheduler.py    (weekly auto-refresh)
```

### 4.1 Chat API (`app_api/routes/chat.py`)

```
app_api/routes/chat.py
  └── agent/chat_engine.py
        ├── rag/search_service.py
        │     ├── database/connection.py
        │     └── rag/embeddings_service.py (optional; for vector search)
        ├── llm/client.py
        ├── llm/prompt_builder.py
        └── backend/knowledge/dal_navigation.json (read at load)
```

- **chat.py**: Validates user message, then calls `get_reply()`.
- **chat_engine**: Checks DalOnline navigation matches first; otherwise calls `search()`, generates answer via LLM (or falls back to top chunk), and builds sources from results.
- **search_service**: Prefers vector search (if embeddings exist), else keyword scoring over `content_chunks`; uses `database.connection` and optionally `rag.embeddings_service`.

### 4.2 Crawler API (`app_api/routes/crawler.py`)

```
app_api/routes/crawler.py
  ├── app_api/tasks/scraping.py            (run_scraping_task, store_page)
  │     ├── data_collector/crawler/site_crawler.py   (UnifiedDalScraper)
  │     ├── data_collector/persistence/page_storage.py (store_page)
  │     ├── data_collector/file_processing/downloader.py
  │     ├── data_collector/file_processing/extractor.py
  │     └── data_collector/persistence/file_storage.py  (save_to_database)
  └── database/connection.py
```

**Flow:** POST `/crawler/scrape` -> background task -> `run_scraping_task()` -> `UnifiedDalScraper.execute()` -> `store_page()` for each page -> for each file link: `download()` -> `extract_text()` -> `save_to_database()`.

### 4.3 Support API (`app_api/routes/support.py`)

```
app_api/routes/support.py
  └── database/support_contacts.json   (read on GET /support)
```

### 4.4 Suggestions API (`app_api/routes/suggestions.py`)

```
app_api/routes/suggestions.py
  └── llm/client.py (generate_answer)
```

POST `/suggestions`: uses LLM to generate follow-up question suggestions based on the latest chat exchange.

### 4.5 File Upload (in `api/main.py`)

```
main.py
  ├── app_api/core/utils.py (chunk_text, save_file_to_db)
  └── database/connection.py (via utils)
```

POST `/files/save`: uses `chunk_text()` and `save_file_to_db()` to store file + chunks.

---

## 5. Section C – Agent (AI / Search)

**No direct entry;** used by `app_api/routes/chat.py` -> `agent/chat_engine.py`.

```
agent/chat_engine.py
  ├── rag/search_service.py
  │     ├── database/connection.py
  │     └── rag/embeddings_service.py (optional)
  ├── llm/client.py
  └── llm/prompt_builder.py
```

| File | Role |
|------|------|
| `agent/chat_engine.py` | `get_reply()`: orchestrates navigation matching, broad-query clarification, search, LLM answer generation, and source formatting |
| `rag/search_service.py` | `search()`: builds source map from DB; vector search if embeddings exist, else keyword scoring over chunks |
| `rag/embeddings_service.py` | `get_embedding()`, `embeddings_available()`; sentence-transformers (local) |
| `llm/client.py` | `generate_answer()`: sends prompt to Ollama LLM |
| `llm/prompt_builder.py` | `build_prompt()`: constructs the LLM prompt from query + context |

---

## 6. Section D – Data Collector (Crawler + File Processing)

### 6.1 Crawler (used by API and by run_pipeline input)

```
data_collector/crawler/site_crawler.py   (UnifiedDalScraper)
  ├── requests, BeautifulSoup, pathlib, json
  └── Writes: data_collector/output/pages/*.json, data_collector/output/files/*.json
```

- **Entry via API:** `app_api/routes/crawler.py` -> `app_api/tasks/scraping.py` -> instantiates `UnifiedDalScraper`, calls `execute()`, then uses `page_storage` and file-processing modules.
- **Entry via CLI:** None for the crawler itself; `run_pipeline.py` consumes crawler output (file links).

### 6.2 File pipeline (standalone script)

**Entry:** `data_collector/run_pipeline.py`

```
run_pipeline.py
  └── data_collector/pipelines/file_pipeline.py (process)
        ├── data_collector/file_processing/downloader.py
        │     └── data_collector/config/setting.py
        ├── data_collector/file_processing/extractor.py
        ├── data_collector/file_processing/cleaner.py
        └── data_collector/persistence/file_storage.py
              ├── database/connection.py
              └── data_collector/file_processing/chunker.py
```

**Input:** `data_collector/output/files/all_unique_file_links.json` (list of file links).  
**Flow:** For each file: download -> extract text -> clean -> save to DB (storage uses chunker for chunks).

### 6.3 Data collector files (used by API or pipeline)

| File | Used By | Role |
|------|---------|------|
| `data_collector/config/setting.py` | downloader | DOWNLOAD_DIR, REQUEST_TIMEOUT, SUPPORTED_EXT |
| `data_collector/file_processing/downloader.py` | file_pipeline, scraping task | Download file from URL to DOWNLOAD_DIR |
| `data_collector/file_processing/extractor.py` | file_pipeline, scraping task | Extract text (PDF, DOCX) |
| `data_collector/file_processing/cleaner.py` | file_pipeline | clean_text() |
| `data_collector/persistence/file_storage.py` | file_pipeline, scraping task | save_to_database(); uses chunker |
| `data_collector/file_processing/chunker.py` | file_storage.py | chunk_text (word-based), token_count |
| `data_collector/persistence/page_storage.py` | scraping task, import script | store_page(); import_json_to_db() |

---

## 7. Section E – Database

**Entry:** All DB access goes through `database/connection.py`.

```
database/connection.py
  └── .env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME)
```

**Used by:** `app_api/core/utils.py`, `app_api/routes/crawler.py`, `rag/search_service.py`, `data_collector/persistence/file_storage.py`, `data_collector/persistence/page_storage.py`, `scripts/*`.

**Static data (read by code):**

| File | Used By |
|------|---------|
| `backend/knowledge/dal_navigation.json` | `agent/chat_engine.py` |
| `database/support_contacts.json` | `app_api/routes/support.py` |

---

## 8. Section F – Scripts (One-Off / Maintenance)

| Script | Depends On | Purpose |
|--------|------------|---------|
| `scripts/backfill_page_chunks.py` | `database/connection.py` | Delete page chunks; recompute from `pages.cleaned_text` into `content_chunks` |
| `scripts/backfill_embeddings.py` | `database/connection.py`, `rag/embeddings_service.py` | Fill `content_chunks.embedding_json` for vector search |
| `scripts/import_json_and_chunk_pages.py` | `database/connection.py`, `data_collector/persistence/page_storage.py` | Import page JSON into DB; then chunk pages into `content_chunks` |

---

## 9. Full Dependency Hierarchy

```
api/main.py
  ├── app_api/core/models.py
  ├── app_api/core/utils.py
  │     └── database/connection.py
  ├── app_api/routes/crawler.py
  │     ├── app_api/tasks/scraping.py
  │     │     ├── data_collector/crawler/site_crawler.py
  │     │     ├── data_collector/persistence/page_storage.py
  │     │     ├── data_collector/file_processing/downloader.py
  │     │     │     └── data_collector/config/setting.py
  │     │     ├── data_collector/file_processing/extractor.py
  │     │     └── data_collector/persistence/file_storage.py
  │     │           ├── database/connection.py
  │     │           └── data_collector/file_processing/chunker.py
  │     └── database/connection.py
  ├── app_api/routes/support.py
  │     └── database/support_contacts.json
  ├── app_api/routes/chat.py
  │     └── agent/chat_engine.py
  │           ├── rag/search_service.py
  │           │     ├── database/connection.py
  │           │     └── rag/embeddings_service.py
  │           ├── llm/client.py
  │           ├── llm/prompt_builder.py
  │           └── backend/knowledge/dal_navigation.json
  ├── app_api/routes/suggestions.py
  │     └── llm/client.py
  └── app_api/jobs/scheduler.py
        └── data_collector/crawler/site_crawler.py

data_collector/run_pipeline.py
  └── data_collector/pipelines/file_pipeline.py
        ├── data_collector/file_processing/downloader.py
        ├── data_collector/file_processing/extractor.py
        ├── data_collector/file_processing/cleaner.py
        └── data_collector/persistence/file_storage.py
              ├── database/connection.py
              └── data_collector/file_processing/chunker.py

scripts/backfill_page_chunks.py
  └── database/connection.py

scripts/backfill_embeddings.py
  ├── database/connection.py
  └── rag/embeddings_service.py

scripts/import_json_and_chunk_pages.py
  ├── database/connection.py
  └── data_collector/persistence/page_storage.py (import_json_to_db)
```

---

## 10. Request Flow Summary

| User Action | Path (simplified) |
|-------------|-------------------|
| Open chat UI | Browser -> Next.js (`page.js` -> `ChatLayout.js`) |
| Send message | ChatLayout -> POST `/api/chat` -> FastAPI POST `/chat` -> `chat_engine.get_reply()` -> (DalOnline nav OR `rag.search` -> DB) -> LLM -> response |
| Trigger scrape | ChatLayout -> POST `/api/dal-info` -> FastAPI POST `/crawler/scrape` -> background: `scraping.run_scraping_task` -> `site_crawler` -> `page_storage` + `downloader`/`extractor`/`file_storage` |
| Check job / stats | ChatLayout -> GET `/api/dal-info` -> FastAPI GET `/crawler/jobs` or `/crawler/stats` |
| Support directory | GET `/support` -> `app_api/routes/support.py` -> `support_contacts.json` |
| File upload | POST `/files/save` -> `api/main.py` -> `utils.chunk_text`, `save_file_to_db` -> DB |
| Follow-up suggestions | POST `/suggestions` -> `app_api/routes/suggestions.py` -> `llm/client.generate_answer` |
