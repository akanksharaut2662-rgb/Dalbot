# Test-Driven Development (TDD)

This document describes the TDD process followed throughout the project and provides commit hashes as evidence.

---

## TDD Process

We followed the Red-Green-Refactor cycle:

1. **Red** - Write a failing test that defines the expected behavior
2. **Green** - Write the minimum implementation to make the test pass
3. **Refactor** - Clean up the code while keeping all tests green

All external dependencies (database, Ollama LLM, HTTP requests) are mocked in tests so they run without infrastructure.

---

## TDD Commit Hashes

The table below shows the examples for commit where tests were written first (Red) and the commit where implementation was added to make them pass (Green).


| Feature | Test File(s) | Red Commit (Test First) | Green Commit (Implementation) |
|---------|-------------|------------------------|------------------------------|
| RAG implementation | `test/rag/test_rag_semantic_search.py` | `4ce9b914` | `094c1d04` |
| Admin Page | `test/api/test_admin_page.py` | `ba297bb2` | `bc89d1bf` |
| Data Freshness | `test/api/test_data_freshness.py` | `5894a2af` | `b3884ef4` |
| Scheduler | `test/jobs/test_scheduler.py`| `023b8ca9` | `c981c0df` |
| Browser Extension | `browser-extension/tests/*.test.js` | `5e9ace9` | `18ac227` |
| Message Pinning | `frontend/__tests__/messagePinning.test.js` | `ffe4da20` | `6aa13111` |
| Chat History Download | `frontend/src/lib/chatHistory.test.mjs` | `40b8adf` | `a456594` |
| Follow-Up Questions | `frontend/src/lib/followUp.test.mjs` | `b5f7d5e8` | `2f87d34f` |
| Conversation Search | `frontend/__tests__/conversationSearch.test.js` | `b60fce0a` | `e78bd83f` |
| LLM Client | `backend/tests/unit_tests/test_llm_client.py` | `c78efd00` | `68839d24` |
| Prompt Builder | `backend/tests/unit_tests/test_prompt_builder.py` | `b2bae882` | `de71218a` |
| Ollama Client | `backend/tests/unit_tests/test_llm_client.py` | `3a379ee7` | `5203e3e3` |
| Suggestions API | `backend/tests/unit_tests/test_suggestions_api.py` | `0718cbe` | `25ed79b` |
| Scroll Button | `test/unit/test_scroll_button.js` | `758a795` | `aa521626` |
| Theme Toggle | `test/unit/test_theme_toggle.js` | `95593ce` | `ee1d002` |
| Browser Extension | `browser-extension/tests/chatClient.test.js` | `5e9ace9` | `18ac227d` |
| Suggestion questions | `backend/tests/unit_tests/test_suggestions_frontend.js` | `6ed49d7` | `e23b999a` |

---

# Test Suite Overview

## Python Tests

#### RAG Tests (`test/rag/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `test_rag_semantic_search.py` | `rag/search_service.py` | `_keyword_score`, `_cosine_similarity`, `_infer_category` |
| `test_rag_chat_engine.py` | `agent/chat_engine.py` | `_build_context`, `_clean_chunk_text`, `_extract_answer_from_top_chunk`, `_format_sources`, `get_reply` (with mocked search) |

#### API Tests (`test/api/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `test_chat_api.py` | `app_api/routes/chat.py` | POST `/chat` validation (400 on empty message), response shape (text + sources), delegation to `get_reply` |
| `test_admin_key.py` | `app_api/routes/crawler.py` | Admin key authentication for scrape endpoints |
| `test_admin_page.py` | `frontend` admin page | Admin dashboard page rendering and access |
| `test_admin_nav_urls.py` | `app_api/routes/chat.py` | DalOnline navigation URL matching |
| `test_data_freshness.py` | `app_api/routes/crawler.py` | Data freshness stats and last-updated timestamps |

#### Data Collector Tests (`test/data_collector/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `test_graduate_studies.py` | `data_collector/crawler/site_crawler.py` | Graduate studies scraping pipeline |
| `test_imported_data.py` | `data_collector/persistence/page_storage.py` | Imported page data integrity |
| `test_program_pages_scraper.py` | `data_collector/crawler/site_crawler.py` | Program pages scraping accuracy |

#### Jobs Tests (`test/jobs/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `test_scheduler.py` | `app_api/jobs/scheduler.py` | Weekly cron job scheduling and execution |

#### Unit Tests (`test/unit/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `unit/agent/test_embeddings_unit.py` | `rag/embeddings_service.py` | Embedding generation, empty input handling, availability check |
| `unit/agent/test_semantic_search_unit.py` | `rag/search_service.py` | Keyword scoring edge cases, cosine similarity, category inference |
| `unit/api/test_crawler_api_unit.py` | `app_api/routes/crawler.py` | Scrape endpoint validation, job tracking, stats retrieval |
| `unit/api/test_main_unit.py` | `api/main.py` | App startup, health check endpoint |
| `unit/api/test_support_api_unit.py` | `app_api/routes/support.py` | Support contact directory response |
| `unit/api/test_utils_unit.py` | `app_api/core/utils.py` | Text chunking, file-to-DB saving |
| `unit/data_collector/crawler/test_site_crawler.py` | `data_collector/crawler/site_crawler.py` | URL extraction, page parsing, link collection |
| `unit/data_collector/persistence/test_file_storage.py` | `data_collector/persistence/file_storage.py` | File record insertion, duplicate handling |
| `unit/data_collector/persistence/test_page_storage.py` | `data_collector/persistence/page_storage.py` | Page storage, update-on-duplicate, JSON imports |
| `unit/data_collector/pipelines/test_pipeline.py` | `data_collector/pipelines/file_pipeline.py` | Pipeline orchestration (download -> extract -> clean -> store) |
| `unit/data_collector/processing/test_file_utils.py` | `data_collector/file_processing/` | Downloader, extractor, cleaner, chunker functions |
| `unit/data_collector/processing/test_link_management.py` | `data_collector/link_management/unique_file_links.py` | Unique file link deduplication |
| `unit/test_scroll_button.js` | `frontend` (scroll button) | Scroll-to-bottom button behavior |
| `unit/test_theme_toggle.js` | `frontend` (theme toggle) | Light/dark mode toggle |

### JavaScript Tests

#### Frontend Tests (`frontend/__tests__/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `messagePinning.test.js` | `frontend/src/lib/messagePinning.mjs` | Pin/unpin messages, pinned message storage |
| `PinnedMessagesPanel.test.js` | `frontend/src/components/PinnedMessagesPanel.js` | Panel rendering, pinned message display |
| `ChatbotWithPinning.integration.test.js` | `frontend/src/components/ChatLayout.js` | End-to-end chat + pinning integration |
| `conversationSearch.test.js` | `frontend/src/lib/conversationSearch.mjs` | Conversation search filtering |

#### Frontend Lib Tests (`frontend/src/lib/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `chatHistory.test.mjs` | `chatHistory.mjs` | Chat history save/load/clear |
| `followUp.test.mjs` | `followUp.mjs` | Follow-up question formatting |

#### Browser Extension Tests (`browser-extension/tests/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `chatClient.test.js` | `src/chatClient.js` | API request formatting, error handling |
| `manifest.test.js` | `manifest.json` | Manifest V3 schema validation |
| `popupAssets.test.js` | `popup.html` / `popup.css` | Asset file existence and structure |
| `popupController.test.js` | `src/popupController.js` | UI state management |
| `popupFlow.test.js` | `src/popupFlow.js` | User interaction flow |

#### Backend Unit Tests (`backend/tests/unit_tests/`)

| Test File | Module Under Test | What Is Tested |
|-----------|-------------------|----------------|
| `test_llm_client.py` | `llm/client.py` | LLM prompt sending, error handling |
| `test_prompt_builder.py` | `llm/prompt_builder.py` | Prompt template construction |
| `test_suggestions_api.py` | `app_api/routes/suggestions.py` | Follow-up suggestion generation |
| `test_suggestions_frontend.js` | Frontend suggestions UI | Suggestion rendering and click handling |

#### Integration Tests (`backend/tests/integration_tests/`)

| Test File | What Is Tested |
|-----------|----------------|
| `test_app_routes_integration.py` | Full API route integration (chat, crawler, support) |
| `test_smoke.py` | Smoke tests for app startup and basic endpoint availability |

---

## How to Run Tests

### All Python Tests (matches CI pipeline)

```bash
# Activate virtual environment
.\.venv\Scripts\Activate.ps1          # Windows
source .venv/bin/activate              # macOS/Linux

# Run all Python tests with coverage
PYTHONPATH=. pytest \
  test/api \
  test/data_collector \
  test/jobs \
  test/rag \
  test/unit/agent \
  test/unit/api \
  test/unit/data_collector/crawler \
  test/unit/data_collector/persistence \
  test/unit/data_collector/pipelines \
  test/unit/data_collector/processing \
  backend/tests/integration_tests \
  backend/tests/unit_tests \
  browser-extension/tests \
  --cov=agent --cov=rag --cov=llm --cov=app_api \
  --cov=data_collector --cov=database --cov=api \
  --cov=backend --cov=browser-extension \
  --cov-report=term-missing \
  -v
```

### Run by Category

```bash
python -m pytest test/rag/ -v          # RAG tests
python -m pytest test/api/ -v          # API tests
python -m pytest test/unit/ -v         # Unit tests
python -m pytest test/jobs/ -v         # Scheduler tests
python -m pytest backend/tests/ -v     # Backend unit + integration tests
```

### Frontend Tests (Next.js)

```bash
cd frontend
npm test
```

### Browser Extension Tests

```bash
cd browser-extension
npm test
```

---

## Test Dependencies

- **Python:** `unittest`, `unittest.mock`, `pytest`, `pytest-cov`, `httpx` (for FastAPI `TestClient`)
- **JavaScript:** Node.js built-in `node --test` runner (browser extension), Jest (frontend)
- **No live infrastructure required:** All database calls, LLM calls, and HTTP requests are mocked
