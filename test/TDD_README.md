# TDD Test Suite (RAG + Groq + Chat API)

Tests are aligned with the current implementation: semantic search, chat engine, Groq (agent/llm), and Chat API.

## Run all TDD tests

From the **project root**:

```bash
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s test -p "test_rag_*.py" -v
python -m unittest discover -s test -p "test_chat_api.py" -v
python -m unittest discover -s test -p "test_llm.py" -v
```

Or run everything under `test/` that matches the new modules:

```bash
python -m unittest discover -s test -p "test_rag_*.py"
python -m unittest discover -s test -p "test_chat_api.py"
python -m unittest discover -s test -p "test_llm.py"
```

## What each file tests

| File | Scope |
|------|--------|
| `test_rag_semantic_search.py` | `_keyword_score`, `_cosine_similarity`, `_infer_category` (agent.semantic_search) |
| `test_rag_chat_engine.py` | `_build_context`, `_clean_chunk_text`, `_extract_answer_from_top_chunk`, `_format_sources`, `get_reply` (with mocked search/Groq) |
| `test_chat_api.py` | POST `/chat` validation (400 on empty message), response shape (text + sources), delegation to `get_reply`; GET `/` |
| `test_llm.py` | `llm_available()` (Groq key), `generate_answer()` empty-input and no-key behavior, `_build_messages()` |

## Dependencies

- No extra test deps: uses `unittest` and `unittest.mock`. FastAPI provides `TestClient` (from Starlette).
- Chat API tests and RAG tests do **not** require a live database or API keys; external calls are mocked.
