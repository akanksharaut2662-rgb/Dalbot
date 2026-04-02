"""
Main FastAPI Application
Combines file upload API and web crawler API
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app_api.core.models import FileData, FileChunk
from app_api.core.utils import save_file_to_db, chunk_text
from app_api.routes.crawler import router as crawler_router
from app_api.routes.support import router as support_router
from app_api.routes.chat import router as chat_router
from app_api.jobs.scheduler import start_scheduler
import logging
from app_api.routes.suggestions import router as suggestions_router



# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# -------------------- Helper Functions --------------------

def log_startup():
    print("=" * 60)
    print("Dalhousie Content Management API Started")
    print("=" * 60)
    print("Available endpoints:")
    print("  - File Upload: POST /files/save")
    print("  - Web Crawler: POST /crawler/scrape")
    print("  - Job Status: GET /crawler/jobs/{job_id}")
    print("  - Statistics: GET /crawler/stats")
    print("  - Chat: POST /chat")
    print("  - API Docs: http://localhost:8000/docs")
    print("=" * 60)

def register_routers(app: FastAPI):
    app.include_router(crawler_router)
    app.include_router(support_router)
    app.include_router(chat_router)
    app.include_router(suggestions_router)


def configure_middleware(app: FastAPI):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Change in production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

@asynccontextmanager
async def lifespan(_app: FastAPI):
    start_scheduler()
    log_startup()
    try:
        yield
    finally:
        print("API shutting down...")

app = FastAPI(
    title="Dalhousie Content Management API",
    description="API for file uploads and web scraping",
    version="2.0.0",
    lifespan=lifespan,
)

register_routers(app)
configure_middleware(app)

# ============ EXISTING FILE UPLOAD API ============

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "Dalhousie Content Management API",
        "status": "running",
        "version": "2.0.0",
        "endpoints": {
            "file_upload": "/files/save",
            "web_crawler": "/crawler/*",
            "chat": "/chat",
            "docs": "/docs"
        }
    }

@app.post("/files/save")
def save_file(file: FileData):
    """
    Save file data to database (existing endpoint)
    """
    # Generate chunks if not provided
    if not file.chunks and file.extracted_text:
        file.chunks = [
            FileChunk(**c) for c in chunk_text(file.extracted_text)
        ]

    success = save_file_to_db(file.model_dump())
    return {"success": success, "url": file.url}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
