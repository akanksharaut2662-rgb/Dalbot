# Dalhousie University AI Chatbot – Project Flow (Working Parts Only)

This document describes the **entry points**, **data flow**, and **dependency hierarchy** of the project using only files that are actually used in the running system. Unused or redundant files are excluded.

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

## 2. High-Level Architecture (Sections)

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
                          database.connection    data_collector/crawler
                          agent/embeddings      data_collector/files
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

**Not used:** `Chatbot.js` (replaced by ChatLayout).

---

## 4. Section B – Backend API (FastAPI)

**Entry:** `api/main.py` (run via uvicorn)

```
api/main.py
  ├── api/models.py              (FileData, FileChunk)
  ├── api/utils.py               (chunk_text, save_file_to_db)
  ├── api/crawler_api.py         (router /crawler)
  ├── api/support_api.py         (router /support)
  └── api/chat_api.py            (router /chat)
```

### 4.1 Chat API (`api/chat_api.py`)

```
chat_api.py
  ├── backend/knowledge/dal_navigation.json   (read at load; keyword -> path)
  └── agent/chat_engine.py
        ├── agent/semantic_search.py
        │     ├── database/connection.py
        │     └── agent/embeddings.py (optional; for vector search)
        └── agent/llm.py (Groq; requires GROQ_API_KEY)
```

- **chat_api**: Loads `dal_navigation.json`; if query matches keywords, returns navigation path; else calls `get_reply()`.
- **chat_engine**: Calls `search()`, then if `GROQ_API_KEY` is set uses `agent.llm.generate_answer()` (Groq) with retrieved context and conversation history; otherwise returns the top chunk. Builds sources from results.
- **semantic_search**: Prefers vector search (if embeddings exist), else keyword scoring over `content_chunks`; uses `database.connection` and optionally `agent.embeddings`.
- **llm**: When `GROQ_API_KEY` is set, generates the reply from context via Groq; see FREE_LLM_SETUP.md.

### 4.2 Crawler API (`api/crawler_api.py`)

```
crawler_api.py
  ├── data_collector/crawler/site_crawler.py   (UnifiedDalScraper)
  ├── data_collector/files/content_storage.py (store_page)
  ├── data_collector/files/downloader.py
  ├── data_collector/files/extractor.py
  ├── data_collector/files/storage.py         (save_to_database)
  └── database/connection.py
```

**Flow:** POST `/crawler/scrape` -> background task -> `UnifiedDalScraper.execute()` -> `store_page()` for each page -> for each file link: `download()` -> `extract_text()` -> `save_to_database()`.

### 4.3 Support API (`api/support_api.py`)

```
support_api.py
  └── database/support_contacts.json   (read on GET /support)
```

### 4.4 File Upload (in `api/main.py`)

```
main.py
  ├── api/utils.py (chunk_text, save_file_to_db)
  └── database/connection.py (via utils)
```

POST `/files/save`: uses `chunk_text()` and `save_file_to_db()` to store file + chunks.

---

## 5. Section C – Agent (AI / Search)

**No direct entry;** used by `api/chat_api.py` -> `agent/chat_engine.py`.

```
agent/chat_engine.py
  ├── agent/semantic_search.py
  │     ├── database/connection.py
  │     └── agent/embeddings.py (optional)
  └── agent/llm.py (Groq)
```

| File | Role |
|------|------|
| `agent/chat_engine.py` | `get_reply()`: calls `search()`, then Groq generation (if GROQ_API_KEY set) or top-chunk fallback; returns text + sources |
| `agent/semantic_search.py` | `search()`: builds source map from DB; vector search if embeddings exist, else keyword scoring over chunks |
| `agent/embeddings.py` | `get_embedding()`, `embeddings_available()`; sentence-transformers (local) |
| `agent/llm.py` | `generate_answer()`: Groq only; context + conversation history for RAG reply |

---

## 6. Section D – Data Collector (Crawler + File Processing)

### 6.1 Crawler (used by API and by run_pipeline input)

```
data_collector/crawler/site_crawler.py   (UnifiedDalScraper)
  ├── requests, BeautifulSoup, pathlib, json
  └── Writes: data_collector/output/pages/*.json, data_collector/output/files/*.json
```

- **Entry via API:** `api/crawler_api.py` instantiates `UnifiedDalScraper`, calls `execute()`, then uses content_storage and file pipeline.
- **Entry via CLI:** None for the crawler itself; `run_pipeline.py` consumes crawler output (file links).

### 6.2 File pipeline (standalone script)

**Entry:** `data_collector/run_pipeline.py`

```
run_pipeline.py
  └── data_collector/pipelines/file_pipeline.py (process)
        ├── data_collector/files/downloader.py
        │     └── data_collector/config/setting.py
        ├── data_collector/files/extractor.py
        ├── data_collector/files/cleaner.py
        └── data_collector/files/storage.py
              ├── database/connection.py
              └── data_collector/files/chunker.py
```

**Input:** `data_collector/output/files/all_unique_file_links.json` (list of file links).  
**Flow:** For each file: download -> extract text -> clean -> save to DB (storage uses chunker for chunks).

### 6.3 Data collector files (used by API or pipeline)

| File | Used By | Role |
|------|---------|------|
| `data_collector/config/setting.py` | downloader | DOWNLOAD_DIR, REQUEST_TIMEOUT, SUPPORTED_EXT |
| `data_collector/files/downloader.py` | file_pipeline, crawler_api | Download file from URL to DOWNLOAD_DIR |
| `data_collector/files/extractor.py` | file_pipeline, crawler_api | Extract text (PDF, DOCX) |
| `data_collector/files/cleaner.py` | file_pipeline | clean_text() |
| `data_collector/files/storage.py` | file_pipeline, crawler_api | save_to_database(); uses chunker |
| `data_collector/files/chunker.py` | storage.py | chunk_text (word-based), token_count |
| `data_collector/files/content_storage.py` | crawler_api, import script | store_page(); import_json_to_db() |

---

## 7. Section E – Database

**Entry:** All DB access goes through `database/connection.py` (except `content_storage.py`, which has its own `get_connection()` but same pattern).

```
database/connection.py
  └── .env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME)
```

**Used by:** api/utils, api/crawler_api, agent/semantic_search, data_collector/files/storage, data_collector/files/content_storage, scripts (backfill_embeddings, backfill_page_chunks, import_json_and_chunk_pages).

**Static data (read by code):**

| File | Used By |
|------|---------|
| `backend/knowledge/dal_navigation.json` | api/chat_api.py |
| `database/support_contacts.json` | api/support_api.py |

---

## 8. Section F – Scripts (One-Off / Maintenance)

| Script | Depends On | Purpose |
|--------|------------|---------|
| `scripts/backfill_page_chunks.py` | database/connection | Delete page chunks; recompute from `pages.cleaned_text` into `content_chunks` |
| `scripts/backfill_embeddings.py` | database/connection, agent/embeddings | Fill `content_chunks.embedding_json` for vector search |
| `scripts/import_json_and_chunk_pages.py` | database/connection, content_storage.import_json_to_db | Import page JSON into DB; then chunk pages into `content_chunks` |

---

## 9. Full Dependency Hierarchy (Working Parts Only)

```
api/main.py
  ├── api/models.py
  ├── api/utils.py
  │     └── database/connection.py
  ├── api/crawler_api.py
  │     ├── data_collector/crawler/site_crawler.py
  │     ├── data_collector/files/content_storage.py  [own get_connection]
  │     ├── data_collector/files/downloader.py
  │     │     └── data_collector/config/setting.py
  │     ├── data_collector/files/extractor.py
  │     ├── data_collector/files/storage.py
  │     │     ├── database/connection.py
  │     │     └── data_collector/files/chunker.py
  │     └── database/connection.py
  ├── api/support_api.py
  │     └── database/support_contacts.json
  └── api/chat_api.py
        ├── backend/knowledge/dal_navigation.json
        └── agent/chat_engine.py
              ├── agent/semantic_search.py
              │     ├── database/connection.py
              │     └── agent/embeddings.py
              └── agent/llm.py (Groq)

data_collector/run_pipeline.py
  └── data_collector/pipelines/file_pipeline.py
        ├── data_collector/files/downloader.py
        ├── data_collector/files/extractor.py
        ├── data_collector/files/cleaner.py
        └── data_collector/files/storage.py
              ├── database/connection.py
              └── data_collector/files/chunker.py

scripts/backfill_page_chunks.py
  └── database/connection.py

scripts/backfill_embeddings.py
  ├── database/connection.py
  └── agent/embeddings.py

scripts/import_json_and_chunk_pages.py
  ├── database/connection.py
  └── data_collector/files/content_storage.py (import_json_to_db)
```

---

## 10. Request Flow Summary

| User Action | Path (simplified) |
|-------------|--------------------|
| Open chat UI | Browser -> Next.js (page.js -> ChatLayout.js) |
| Send message | ChatLayout -> POST /api/chat -> FastAPI POST /chat -> chat_api -> (dal_navigation or chat_engine -> semantic_search -> DB) -> response |
| Trigger scrape | ChatLayout -> POST /api/dal-info -> FastAPI POST /crawler/scrape -> background: site_crawler -> content_storage + downloader/extractor/storage |
| Check job / stats | ChatLayout -> GET /api/dal-info -> FastAPI GET /crawler/jobs or /crawler/stats |
| Support directory | GET /support -> support_api -> support_contacts.json |
| File upload | POST /files/save -> main -> utils.chunk_text, save_file_to_db -> DB |

This file describes only the **working** entry points and dependencies; unused files (e.g. `Unified_crawler.py`, `Chatbot.js`, `scraper_api.py`, `combine_unique_file_links.py`, `migrate.py`) are not included in the hierarchy above.
