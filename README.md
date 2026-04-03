# Dalhousie University AI Chatbot (DalBot)

Project Overview:

The DalBot is an intelligent, web-based conversational system designed to help students, applicants, and visitors quickly access accurate information from official Dalhousie University sources.

Instead of relying on static FAQs or manual search, the chatbot uses natural language understanding and semantic search to deliver context-aware responses sourced directly from Dalhousie University’s public website content.

The system is built with scalability, maintainability, and academic integrity in mind, making it suitable for future expansion across additional university services.

Project Objectives

•	Provide accurate and up-to-date answers using official Dalhousie University web content
•	Enable natural language interaction for common academic and administrative queries
•	Reduce manual effort required to search university websites
•	Demonstrate practical application of AI, NLP, and database design concepts
•	Design a modular and extensible 

Key Features

•	Natural language query understanding
•	Sitemap-based web scraping from official Dalhousie University pages
•	Semantic search using text embeddings
•	Context-aware multi-turn conversations
•	Chrome browser extension
•	Support contact directory
•	Scheduled weekly data refresh


---

## System Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│     FRONTEND     │     │   BACKEND API    │     │    DATA LAYER    │
│    (Next.js)     │────▶│    (FastAPI)     │────▶│  (MySQL + JSON) │
└──────────────────┘     └──────────────────┘     └──────────────────┘
                                  │                        │
                                  ▼                        ▼
                         ┌──────────────────┐     ┌──────────────────┐
                         │   AGENT (AI)     │     │  DATA COLLECTOR  │
                         │  Chat + Search   │     │  Crawler + Files │
                         └──────────────────┘     └──────────────────┘
```

| Component | Directory | Description |
|-----------|-----------|-------------|
| **Frontend** | `frontend/` | Next.js 15 chat UI with MUI, admin panel, theme toggle |
| **API Composition** | `api/` | FastAPI app factory, middleware, and router registration |
| **API Layer** | `app_api/` | HTTP routes, shared models/utilities, background jobs |
| **Agent** | `agent/` | Chat orchestration (builds replies using RAG + LLM) |
| **RAG** | `rag/` | Semantic search and text embeddings service |
| **LLM** | `llm/` | LLM client (Ollama) and prompt builder |
| **Data Collector** | `data_collector/` | Web crawler, file download/extract/store pipeline |
| **Database** | `database/` | MySQL schema, connection helper, migrations |
| **Browser Extension** | `browser-extension/` | Chrome/Edge Manifest V3 popup chatbot |
| **Backend** | `backend/` | DalOnline navigation knowledge and additional tests |
| **Scripts** | `scripts/` | Maintenance utilities for backfilling embeddings and chunks |
| **Tests** | `test/` | Unit and integration tests (Python + JS) |

---

## Build & Deployment

### Prerequisites

- Python 3.11+
- Node.js 20+
- Docker & Docker Compose (for containerised deployment)
- MySQL 8.x (provided by course infrastructure, or local)
- Ollama (LLM runtime)

> For the full list of Python and JavaScript dependencies, see [docs/dependencies.md](docs/dependencies.md).

---

### Option A - Local Development (Without Docker)

#### 1. Clone & Configure

```bash
git clone https://git.cs.dal.ca/courses/2026-winter/csci-5308/group03.git
cd group03
```

Create a `.env` file in the project root:

```env
DB_HOST=<your-db-host>
DB_PORT=3306
DB_USER=<your-db-user>
DB_PASSWORD=<your-db-password>
DB_NAME=<your-db-name>
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=phi3
```

#### 2. Backend Setup

```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

#### 3. Database Setup

```bash
mysql -u <DB_USER> -p <DB_NAME> < database/create_tables.sql
```

#### 4. Start Ollama & Pull Model

```bash
ollama serve
ollama pull phi3
```

#### 5. Start Backend

```bash
uvicorn api.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

#### 6. Start Frontend

```bash
cd frontend
npm install
npm run dev
```

The UI will be available at `http://localhost:3000`.

---

### Option B - Docker Compose

This starts all three services (Ollama, Backend, Frontend) together.

```bash
docker-compose build --no-cache
docker-compose up
```

| Service | Container | Port | Description |
|---------|-----------|------|-------------|
| Ollama | `dal_ollama` | `11434` | LLM runtime (auto-downloads models) |
| Backend | `dal_backend` | `8000` | FastAPI server |
| Frontend | `dal_frontend` | `3000` | Next.js UI |

To stop:

```bash
docker-compose down
```

To rebuild after code changes:

```bash
docker-compose up --build
```

> **Note:** The `.env` file is automatically loaded by the backend container. The frontend connects to the backend via the internal Docker network (`http://backend:8000`).

---

### Option C - Dalhousie VM Deployment

#### 1. SSH into the VM

```bash
ssh student@csci5308-vm4.research.cs.dal.ca
```

#### 2. Clone / Pull Latest Code

```bash
cd /path/to/group03
git pull origin main
```

#### 3. Set Up the Database

```bash
mysql -u CSCI5308_4_DEVINT_USER -p CSCI5308_4_DEVINT
```

```sql
USE CSCI5308_4_DEVINT;
SOURCE database/create_tables.sql;
```

#### 4. Install Dependencies & Run

```bash
# Backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --host 0.0.0.0 --port 8000 &

# Frontend
cd frontend
npm install
npm run build
npm start &
```

Alternatively, use Docker Compose on the VM:

```bash
docker-compose up --build -d
```

---

## Documentation

Detailed documentation is available in the [`docs/`](docs/) folder:

| Document | Description |
|----------|-------------|
| [Dependencies](docs/dependencies.md) | Full list of Python and Node.js dependencies with descriptions |
| [Usage Scenarios](docs/UsageScenarios.md) | End-to-end user and admin workflows |
| [Design Principles](docs/DesignPrinciples.md) | SOLID principles, LCOM metrics, design smell analysis |
| [TDD & Testing](docs/TDD%20and%20Testing.md) | TDD process, commit hashes, test suite overview, and how to run tests |
| [Architectural Decisions](docs/architectural-decisions.md) | Key technical decisions and rationale |
| [Project Flow](docs/PROJECT_FLOW.md) | Full dependency hierarchy and request flow |
| [Refactoring Records](docs/REFACTORING_README.md) | Design and implementation smell remediation log |

---

## Project Structure

```
group03/
├── api/                    # FastAPI app factory and router registration
├── app_api/                # HTTP routes, shared models/utilities, background jobs
│   ├── core/               #   Shared Pydantic models and helper functions
│   ├── jobs/               #   Background scheduler (weekly auto-refresh)
│   ├── routes/             #   Endpoint routers (chat, crawler, support, suggestions)
│   └── tasks/              #   Background scraping task logic
├── agent/                  # Chat orchestration (combines RAG + LLM into replies)
├── rag/                    # Semantic search and text embedding service
├── llm/                    # LLM client (Ollama) and prompt builder
├── backend/                # DalOnline navigation knowledge and additional tests
├── browser-extension/      # Chrome/Edge Manifest V3 popup extension
├── data_collector/         # Web crawler, file processing pipeline
│   ├── crawler/            #   Site scraping and link extraction
│   ├── file_processing/    #   Download, extract, clean document files
│   ├── link_management/    #   File link deduplication
│   ├── persistence/        #   Database storage (pages and files)
│   └── pipelines/          #   High-level file processing orchestration
├── database/               # MySQL schema, connection helper, migrations
├── docs/                   # Project documentation
├── frontend/               # Next.js 15 chat UI with MUI
├── scripts/                # Data backfill and import utilities
├── test/                   # Unit and integration tests
├── .gitlab-ci.yml          # CI/CD pipeline configuration
├── Dockerfile              # Backend Docker image
├── docker-compose.yml      # Multi-service orchestration
├── requirements.txt        # Python dependencies
└── README.md               # Project documentation
```

---

## Team

Group 03 - CSCI 5308, Winter 2026, Dalhousie University
