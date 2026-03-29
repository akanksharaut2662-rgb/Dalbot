# TDD Test Suite (RAG + Chat API)

Tests are aligned with the current implementation: semantic search, chat engine, and Chat API.

## Run all TDD tests

From the **project root**:

```bash
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s test/rag -p "test_rag_*.py" -v
python -m unittest discover -s test/api -p "test_chat_api.py" -v
```

## What each file tests

| File | Scope |
|------|--------|
| `rag/test_rag_semantic_search.py` | `_keyword_score`, `_cosine_similarity`, `_infer_category` (`rag.search_service`) |
| `rag/test_rag_chat_engine.py` | `_build_context`, `_clean_chunk_text`, `_extract_answer_from_top_chunk`, `_format_sources`, `get_reply` (with mocked search) |
| `api/test_chat_api.py` | POST `/chat` validation (400 on empty message), response shape (text + sources), delegation to `get_reply`; GET `/` |

## Dependencies

- No extra test deps: uses `unittest` and `unittest.mock`. FastAPI provides `TestClient` (from Starlette).
- Chat API tests and RAG tests do **not** require a live database or API keys; external calls are mocked..
