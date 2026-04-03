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

---

## Build & Deployment

This section provides step-by-step instructions to get DalBot running on your system. For the most reliable experience, we recommend **Option A (Docker)**.

### Prerequisites

Before you begin, ensure you have the following installed:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Recommended for easiest setup)
- [Python 3.11+](https://www.python.org/downloads/)
- [Node.js 20+](https://nodejs.org/en/download/)
- [Ollama](https://ollama.com/) (Local LLM runtime)
- [MySQL 8.x](https://dev.mysql.com/downloads/installer/) (Or use the provided course host)

> [!TIP]
> For a full list of dependencies, see [docs/dependencies.md](docs/dependencies.md).

---

### Option A - Quick Start (Docker Compose)

This is the fastest method. It starts the **Ollama** engine, the **FastAPI Backend**, and the **Next.js Frontend** simultaneously.

#### 1. Setup Environment
Create a `.env` file in the root directory (see the [Environment Variables](#-environment-variables) section below for values).

#### 2. Launch Services
```bash
docker-compose up --build -d
```

#### 3. Initialize the AI Model
DalBot requires the `phi3` model. Run this command to pull it into the running container:
```bash
docker exec -it dal_ollama ollama pull phi3
```

#### 4. Seed Initial Knowledge (Mandatory)
The database starts empty. Run this script to import Dalhousie course data into your database:
```bash
python scripts/import_json_and_chunk_pages.py
```

---

### Option B - Local Development (Manual Setup)

#### 1. Clone & Env
```bash
git clone https://git.cs.dal.ca/courses/2026-winter/csci-5308/group03.git
cd group03
# Create .env based on the template below
```

#### 2. Backend & Database
```bash
# Setup Python Environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Windows
source .venv/bin/activate       # macOS/Linux
pip install -r requirements.txt

# Initialize Database Schema
# (Replace placeholders with your .env credentials)
mysql -h <DB_HOST> -u <DB_USER> -p <DB_NAME> < database/create_tables.sql
```

#### 3. AI engine (Ollama)
```bash
ollama serve           # Start the engine
ollama pull phi3       # Download the model
```

#### 4. Seed Data & Run
```bash
# Import the initial Dalhousie knowledge base
python scripts/import_json_and_chunk_pages.py

# Launch the Backend
uvicorn api.main:app --reload --port 8000
```

#### 5. Frontend
```bash
cd frontend
npm install
npm run dev
```

---

### Environment Variables

Create a `.env` file in the project root with these exact keys:

| Key | Description | Default / Example |
|-----|-------------|-------------------|
| `DB_HOST` | Database server address | `db-5308.cs.dal.ca` |
| `DB_PORT` | MySQL port | `3306` |
| `DB_USER` | MySQL username | `CSCI5308_4_DEVINT_USER` |
| `DB_PASSWORD` | MySQL password | *(Provided by course)* |
| `DB_NAME` | MySQL database name | `CSCI5308_4_DEVINT` |
| `ADMIN_KEY` | Key for triggering crawls | `your_secret_admin_key` |
| `OLLAMA_HOST` | Ollama API endpoint | `http://localhost:11434` |
| `OLLAMA_MODEL` | AI model to use | `phi3` |

---

### Post-Setup Verification

Once everything is started, you can verify the system at these locations:

1.  **Chat Interface**: [http://localhost:3000](http://localhost:3000)
    *   *Test Query:* "What are the graduate requirements for Computer Science?"
2.  **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs) (Interactive Swagger UI)
3.  **Admin / Crawler Stats**: Go to [http://localhost:3000](http://localhost:3000) and click the **Admin** or **Crawler** tabs. (Requires your `ADMIN_KEY`).

---

### Troubleshooting

| Issue | Solution |
|-------|----------|
| **"Could not connect to LLM"** | Ensure `ollama serve` is running and you have run `ollama pull phi3`. |
| **"Empty search results"** | Ensure you have run `python scripts/import_json_and_chunk_pages.py` to seed the database. |
| **"Access Denied for user..."** | Double-check your `.env` database credentials and ensures your IP is whitelisted (if using Dal infrastructure). |
| **"Port X already in use"** | Change the port in `docker-compose.yml` or stop the conflicting service. |

---

### Dalhousie VM Deployment (Standard Production)

#### 1. SSH & Pull
```bash
ssh student@csci5308-vm4.research.cs.dal.ca
cd /path/to/group03 && git pull origin main
```

#### 2. Run with Docker Compose
```bash
docker-compose up -d --build
# Then follow the Docker steps for pulling the model and seeding data
```

---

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
