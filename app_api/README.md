# app_api

**Purpose**: Contains the FastAPI application's REST API layer.

**Directories**:
- `core/`: Shared Pydantic models (`FileData`, `FileChunk`) and utility functions (`chunk_text`, `save_file_to_db`).
- `jobs/`: Background scheduler for weekly automated data refresh.
- `routes/`: HTTP endpoint routers (`chat`, `crawler`, `support`, `suggestions`).
- `tasks/`: Background task logic for web scraping operations.
