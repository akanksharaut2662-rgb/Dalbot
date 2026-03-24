"""
Main FastAPI Application
Combines file upload API and web crawler API
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.models import FileData
from api.utils import save_file_to_db, chunk_text
from api.crawler_api import router as crawler_router
from api.support_api import router as support_router
from api.chat_api import router as chat_router
from api.scheduler import start_scheduler
import logging
from api.suggestions_api import router as suggestions_router 



# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

app = FastAPI(
    title="Dalhousie Content Management API",
    description="API for file uploads and web scraping",
    version="2.0.0"
)

# Web and Support service crawler API

app.include_router(crawler_router)
app.include_router(support_router)
app.include_router(chat_router)
app.include_router(suggestions_router)

# Add CORS middleware (configure origins as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
        file.chunks = chunk_text(file.extracted_text)
    success = save_file_to_db(file.dict())
    return {"success": success, "url": file.url}


# ============ STARTUP/SHUTDOWN EVENTS ============

@app.on_event("startup")
async def startup_event():
    start_scheduler()
    print("="*60)
    print("Dalhousie Content Management API Started")
    print("="*60)
    print("Available endpoints:")
    print("  - File Upload: POST /files/save")
    print("  - Web Crawler: POST /crawler/scrape")
    print("  - Job Status: GET /crawler/jobs/{job_id}")
    print("  - Statistics: GET /crawler/stats")
    print("  - Chat: POST /chat")
    print("  - API Docs: http://localhost:8000/docs")
    print("="*60)

@app.on_event("shutdown")
async def shutdown_event():
    print("API shutting down...")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
