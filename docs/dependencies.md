# Dependencies

This document lists all runtime, development, and infrastructure dependencies required by the project.

---

## Python Dependencies

All Python packages are listed in [`requirements.txt`](../requirements.txt) at the project root.

| Package | Version | Purpose | Used By |
|---------|---------|---------|---------|
| `fastapi` | latest | Async web framework for building the REST API | `api/main.py`, `app_api/routes/*` |
| `uvicorn` | latest | ASGI server to run FastAPI in development and production | `api/main.py` |
| `requests` | latest | HTTP client for fetching web pages, sitemaps, and external APIs | `data_collector/crawler/`, `llm/client.py` |
| `beautifulsoup4` | latest | HTML/XML parser for extracting content from crawled pages | `data_collector/crawler/site_crawler.py` |
| `python-dotenv` | latest | Loads environment variables from `.env` file | `database/connection.py` |
| `pdfplumber` | latest | PDF text extraction | `data_collector/file_processing/extractor.py` |
| `python-docx` | latest | Reads and processes `.docx` Word documents | `data_collector/file_processing/extractor.py` |
| `mysql-connector-python` | latest | MySQL database connector for Python | `database/connection.py` |
| `sentence-transformers` | latest | Local text embedding models for semantic/vector search (no API key needed) | `rag/embeddings_service.py` |
| `apscheduler` | latest | Background job scheduler for automated weekly data refresh | `app_api/jobs/scheduler.py` |

> **Note:** `fitz` (PyMuPDF) and `docx2txt` are listed in `requirements.txt` as legacy entries. The current `extractor.py` uses `pdfplumber` and `python-docx` exclusively.

### Development / Testing Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pytest` | latest | Test runner for Python unit and integration tests |
| `pytest-cov` | latest | Code coverage reporting for pytest |
| `httpx` | latest | Async HTTP client used by FastAPI `TestClient` for API testing |

### Transitive / Implicit Dependencies

| Package | Included With | Purpose |
|---------|---------------|---------|
| `starlette` | `fastapi` | Provides `TestClient` for API testing |
| `torch` (CPU) | `sentence-transformers` | PyTorch runtime for embedding model inference |
| `pydantic` | `fastapi` | Request/response data validation and serialisation |

---

## Frontend Dependencies (Node.js)

All frontend packages are listed in [`frontend/package.json`](../frontend/package.json).

### Runtime Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `next` | 15.2.3 | React framework for the web UI (SSR, routing, API routes) |
| `react` | ^19.0.0 | UI component library |
| `react-dom` | ^19.0.0 | React DOM rendering |
| `@mui/material` | ^6.2.0 | Material UI component library (buttons, inputs, dialogs, etc.) |
| `@mui/icons-material` | ^6.2.0 | Material UI icon set |
| `@emotion/react` | ^11.13.5 | CSS-in-JS engine required by MUI |
| `@emotion/styled` | ^11.13.5 | Styled components API for Emotion |
| `tailwindcss` | ^4.0.0 | Utility-first CSS framework |

### Development Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `eslint` | ^9.16.0 | JavaScript/JSX linter |
| `eslint-config-next` | 15.2.3 | Next.js-specific ESLint rules |
| `@tailwindcss/postcss` | ^4.0.0 | PostCSS plugin for Tailwind |
| `jest` | ^29.7.0 | JavaScript test runner for frontend tests |
| `jest-environment-jsdom` | ^29.7.0 | Browser-like DOM environment for Jest tests |
| `@testing-library/react` | ^16.2.0 | React component testing utilities |
| `@testing-library/jest-dom` | ^6.6.3 | Custom Jest matchers for DOM assertions |

---

## Browser Extension Dependencies

Listed in [`browser-extension/package.json`](../browser-extension/package.json).

| Package | Version | Purpose |
|---------|---------|---------|
| (no runtime deps) | - | Pure vanilla JS; no external packages |

Testing uses Node.js built-in `node --test` runner (no additional test libraries).

---

## Infrastructure Dependencies

| Tool | Version | Purpose |
|------|---------|---------|
| **Python** | 3.11+ | Backend runtime |
| **Node.js** | 20+ | Frontend runtime and build toolchain |
| **npm** | 10+ | Node.js package manager |
| **MySQL** | 8.x | Primary relational database |
| **Docker** | 24+ | Containerisation of backend, frontend, and Ollama |
| **Docker Compose** | 2.x | Multi-container orchestration |
| **Ollama** | latest | Local LLM runtime for inference (runs `phi3` or `tinyllama` model) |
| **Git** | 2.x | Version control |

---

## Environment Variables

The backend reads configuration from a `.env` file. Required variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `DB_HOST` | MySQL database host | `db-5308.cs.dal.ca` |
| `DB_PORT` | MySQL database port | `3306` |
| `DB_USER` | MySQL username | `CSCI5308_4_DEVINT_USER` |
| `DB_PASSWORD` | MySQL password | *(set securely)* |
| `DB_NAME` | MySQL database name | `CSCI5308_4_DEVINT` |
| `OLLAMA_HOST` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | LLM model name to use | `phi3` or `tinyllama` |
