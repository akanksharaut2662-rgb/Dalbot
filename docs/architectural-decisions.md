# Architectural Decisions

This document explains the key technical and architectural decisions made for the Dalhousie AI Chatbot (DalBot) project, and the reasoning behind each choice.

---

## 1. Scraping Approach

**Decision:**
We implemented a controlled, multi-stage web scraping approach using structured crawlers that output intermediate JSON files.

**Why this approach?**
- The Dalhousie website is content-rich and hierarchical, not a flat API.
- Graduate program information is distributed across program landing pages, internal navigation pages, and detail subpages.
- A single-pass scraper would either miss content or over-fetch irrelevant pages.

**How it works:**
- Stage 1: Extract seed URLs from the sitemap by scope (graduate, admissions, campus, admin, study, programs)
- Stage 2: Scrape structured content (title, headings, main content, links)
- Stage 3: Follow internal links to scrape extended content
- Each stage outputs JSON for traceability and debugging

**Benefits:**
- Improves scraping reliability
- Allows partial re-runs without re-scraping everything
- Makes debugging and validation easier
- Enables dry-run demos without touching the database

---

## 2. Data Storage Strategy (MySQL)

**Decision:**
MySQL (relational database) was provided by the course infrastructure. We chose to use a normalized schema instead of flat files or NoSQL.

**Why MySQL?**
- Provided and supported by the course infrastructure
- Strong fit for structured, relational data
- Enforces data integrity via primary keys, foreign keys, and unique constraints (URL-based deduplication)

**Schema Design:**

| Table | Purpose |
|-------|---------|
| `urls` | Canonical URL registry for all discovered pages and files |
| `pages` | Stores crawled HTML content (title, headings, main content, cleaned text) |
| `files` | Stores processed documents (PDFs, DOCX) with extracted text |
| `content_chunks` | AI-readable text chunks (used by the RAG search engine) |
| `search_index` | Keyword-based search index |
| `chat_sessions` | Stores chatbot session metadata |
| `chat_messages` | Stores user messages and AI responses per session |

This design avoids duplication (via `UNIQUE(url)` and `get_or_create` logic) and supports future querying and chatbot matching.

---

## 3. Architecture Style

**Decision:**
Adopt a modular, layered architecture with clear separation of concerns.

**Structure:**

```
Frontend (Next.js)  ->  API Layer (FastAPI)  ->  Agent + RAG Layer  ->  Database (MySQL)
                                             ->  Data Collector     ->  Database (MySQL)
```

Each layer is a separate package:

| Package | Responsibility |
|---------|----------------|
| `frontend/` | Chat UI, admin dashboard, theme toggle |
| `app_api/routes/` | HTTP endpoints (chat, crawler, support, suggestions) |
| `app_api/core/` | Shared models and utilities |
| `app_api/jobs/` | Background job scheduling |
| `agent/` | Chat orchestration (builds replies using RAG + LLM) |
| `rag/` | Semantic search and text embeddings |
| `llm/` | LLM communication and prompt construction |
| `data_collector/` | Web crawling and file processing pipeline |
| `database/` | Centralised database connection |

**Why this architecture?**
- Supports Agile development and parallel teamwork
- Makes the system testable, debuggable, and extensible
- Prevents tight coupling between scraping, AI, and the API layer

**Design Principles Applied:**
- Separation of concerns
- Idempotent database writes
- Single source of truth (URL-based pages)

---

## 4. RAG Pipeline (Retrieval-Augmented Generation)

**Decision:**
Use a Retrieval-Augmented Generation approach where the chatbot retrieves relevant content chunks from the database and passes them as context to a local LLM for answer generation.

**Why RAG?**
- The LLM alone does not have knowledge of Dalhousie-specific content
- Fine-tuning a model would be costly and hard to maintain
- RAG allows the system to always use up-to-date scraped content
- If the LLM is unavailable, the system falls back to returning the top search result directly

**How it works:**
1. User sends a query
2. `rag/search_service.py` searches `content_chunks` using vector similarity (if embeddings exist) or keyword scoring (fallback)
3. Top results are passed to `llm/prompt_builder.py` which builds a context-aware prompt
4. `llm/client.py` sends the prompt to Ollama and returns the generated answer
5. If Ollama is down, `agent/chat_engine.py` extracts the answer directly from the top chunk

---

## 5. LLM Integration (Ollama)

**Decision:**
Use Ollama as a local LLM runtime running lightweight models (`phi3` or `tinyllama`) instead of cloud APIs like OpenAI.

**Why Ollama?**
- Free, no API keys required
- Runs locally or in Docker (no external network dependency)
- Privacy: user queries never leave the server
- Small models (`phi3`, `tinyllama`) run on modest hardware

**Architecture:**
The LLM is abstracted behind `llm/client.py`. The rest of the system calls `generate_answer(prompt)` without knowing the provider. This allows swapping Ollama for OpenAI or another provider by changing only one file.

---

## 6. Duplicate Handling Strategy

**Decision:**
Handle duplicates at the database layer, not the scraper.

**Why?**
- Overlapping URLs are expected when crawling internal links across scopes
- The database enforces uniqueness using `UNIQUE(url)` and `get_or_create` logic in `page_storage.py` and `file_storage.py`

This allows safe re-runs, dry runs, and demos without corrupting data.

---

## 7. API Service Design

**Decision:**
Expose all functionality as REST API endpoints using FastAPI, with routers separated by domain.

**Why?**
- Allows repeatable and controlled execution of scraping tasks
- Enables automation (scheduled crawls via `app_api/jobs/scheduler.py`)
- Provides a clear system boundary between ingestion and usage
- Supports dry runs and safe demos without duplicating data

**Router structure:**
- `app_api/routes/chat.py` - `/chat` (user queries)
- `app_api/routes/crawler.py` - `/crawler` (scrape jobs, stats)
- `app_api/routes/support.py` - `/support` (contact directory)
- `app_api/routes/suggestions.py` - `/suggestions` (follow-up questions)

---

## 8. Browser Extension

**Decision:**
Build a Chrome/Edge browser extension (Manifest V3) that provides a popup chat interface accessible from any browser tab.

**Why?**
- Allows users to access the chatbot without navigating to a separate website
- Lightweight: pure vanilla JavaScript with no runtime dependencies
- Connects to the same backend API (`POST /chat`) as the main frontend

---

## 9. Scheduled Auto-Refresh

**Decision:**
Use APScheduler to schedule a weekly full scrape every Monday at 3 AM so that the knowledge database stays current without manual intervention.

**Why?**
- Dalhousie's website content changes over time (deadlines, new programs, updated pages)
- Manual scraping is error-prone and easy to forget
- Weekly cadence balances freshness with server load

**Implementation:** `app_api/jobs/scheduler.py` registers a cron job at API startup.

---

## 10. Package Refactoring (Separation by Concern)

**Decision:**
Refactor the original flat package structure into domain-specific packages to eliminate architectural "Feature Concentration" smells detected by DesigniteP.

**Before (original):**
```
agent/          # Mixed: chat engine + search + embeddings + LLM + prompts
api/            # Mixed: all routes + models + utils + scheduler
data_collector/files/   # Mixed: download + extract + clean + chunk + store
```

**After (refactored):**
```
agent/          # Chat orchestration only
rag/            # Search + embeddings (RAG concern)
llm/            # LLM client + prompt builder
app_api/routes/ # HTTP endpoints only
app_api/core/   # Shared models and utilities
app_api/jobs/   # Background scheduling
data_collector/file_processing/  # Download, extract, clean
data_collector/persistence/      # Database storage
data_collector/link_management/  # File link deduplication
```

**Why?**
- Each package now has a single architectural concern
- Reduces Feature Concentration smell (validated by DPy)
- Makes onboarding easier since new developers can navigate by domain
- Aligns with Single Responsibility Principle at the package level

---

## Conclusion

The chosen architecture balances reliability, clarity, and extensibility, while remaining realistic for a student team working under Agile constraints. Key decisions (RAG, Ollama, modular routers, package refactoring) were driven by the need for testability, zero-cost infrastructure, and clean separation of concerns.
