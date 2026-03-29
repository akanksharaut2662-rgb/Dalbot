"""
Crawler API - Endpoints for web scraping and file processing.
Integrates with site_crawler.py, page_storage.py, and file_storage.py.
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import logging
import os

# Import existing modules
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))

from data_collector.crawler.site_crawler import UnifiedDalScraper
from data_collector.file_processing.downloader import download
from data_collector.file_processing.extractor import extract_text
from data_collector.persistence.file_storage import save_to_database
from data_collector.persistence.page_storage import store_page
from database.connection import get_connection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/crawler", tags=["Web Crawler"])

# In-memory job tracking
jobs = {}

# ============ REQUEST/RESPONSE MODELS ============

class ScrapeRequest(BaseModel):
    scope: str
    max_pages: Optional[int] = 1000
    incremental: Optional[bool] = True
    download_files: Optional[bool] = True

class ScrapeResponse(BaseModel):
    job_id: str
    status: str
    message: str
    started_at: str

class JobStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    scope: str
    started_at: str
    completed_at: Optional[str] = None
    pages_scraped: int = 0
    files_processed: int = 0
    errors: List[str] = []
    details: Optional[Dict] = None

# ============ BACKGROUND TASK ============

async def run_scraping_task(
    job_id: str,
    scope: str,
    max_pages: int,
    incremental: bool,
    download_files: bool
):
    """
    Background task to run the complete scraping pipeline
    """
    try:
        jobs[job_id]["status"] = "running"
        logger.info(f"[{job_id}] Starting scrape for scope: {scope}")
        
        # Step 1: Run web scraper
        logger.info(f"[{job_id}] Initializing scraper...")
        scraper = UnifiedDalScraper(
            scope=scope,
            max_pages=max_pages,
            incremental=incremental
        )
        
        # Execute scraping
        logger.info(f"[{job_id}] Executing scrape...")
        all_pages, file_links = scraper.execute()
        
        logger.info(f"[{job_id}] Scraped {len(all_pages)} pages, found {len(file_links)} file links")
        
        # Step 2: Store pages in database
        logger.info(f"[{job_id}] Storing pages to database...")
        pages_stored = 0
        pages_errors = []
        
        for page in all_pages:
            try:
                if store_page(page):
                    pages_stored += 1
            except Exception as e:
                error_msg = f"Error storing page {page.get('url', '')}: {str(e)}"
                logger.error(f"[{job_id}] {error_msg}")
                pages_errors.append(error_msg)
        
        logger.info(f"[{job_id}] Stored {pages_stored}/{len(all_pages)} pages")
        
        # Step 3: Process and store files
        files_processed = 0
        files_errors = []
        
        if download_files and file_links:
            logger.info(f"[{job_id}] Processing {len(file_links)} files...")
            
            for file_link in file_links:
                try:
                    file_url = file_link.get('file_url')
                    file_type = file_link.get('file_type')
                    
                    # Download file
                    logger.info(f"[{job_id}] Downloading: {file_url}")
                    local_path = download(file_url)
                    
                    if local_path:
                        # Extract text
                        logger.info(f"[{job_id}] Extracting text from: {local_path.name}")
                        extracted_text = extract_text(local_path)
                        
                        # Store in database
                        file_name = local_path.name
                        file_size = local_path.stat().st_size if local_path.exists() else 0
                        
                        save_to_database(
                            url=file_url,
                            file_name=file_name,
                            file_type=file_type,
                            file_size=file_size,
                            extracted_text=extracted_text
                        )
                        
                        files_processed += 1
                        logger.info(f"[{job_id}] Successfully processed: {file_name}")
                    
                except Exception as e:
                    error_msg = f"Error processing file {file_link.get('file_url', '')}: {str(e)}"
                    logger.error(f"[{job_id}] {error_msg}")
                    files_errors.append(error_msg)
            
            logger.info(f"[{job_id}] Processed {files_processed}/{len(file_links)} files")
        
        # Update job status
        jobs[job_id].update({
            "status": "completed",
            "completed_at": datetime.now().isoformat(),
            "pages_scraped": pages_stored,
            "files_processed": files_processed,
            "errors": pages_errors + files_errors,
            "details": {
                "total_pages_found": len(all_pages),
                "total_files_found": len(file_links),
                "pages_stored": pages_stored,
                "files_processed": files_processed,
                "pages_failed": len(pages_errors),
                "files_failed": len(files_errors)
            }
        })
        
        logger.info(f"[{job_id}] Job completed successfully")
        
    except Exception as e:
        logger.error(f"[{job_id}] Job failed: {str(e)}", exc_info=True)
        jobs[job_id].update({
            "status": "failed",
            "completed_at": datetime.now().isoformat(),
            "errors": [str(e)]
        })

# ============ API ENDPOINTS ============

@router.post("/scrape", response_model=ScrapeResponse)
async def trigger_scrape(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    x_admin_key: Optional[str] = Header(None),
):
    """
    Trigger web scraping for a specific scope.
    Requires X-Admin-Key header matching the ADMIN_KEY env variable.
    """
    expected_key = os.getenv("ADMIN_KEY", "").strip()
    if not expected_key or x_admin_key != expected_key:
        raise HTTPException(status_code=403, detail="Forbidden: invalid or missing admin key")
    
    valid_scopes = ["graduate", "programs", "admin", "admissions", "study", "campus", "all"]
    
    if request.scope not in valid_scopes:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scope. Must be one of: {', '.join(valid_scopes)}"
        )
    
    # Generate job ID
    job_id = f"{request.scope}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Initialize job tracking
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "scope": request.scope,
        "started_at": datetime.now().isoformat(),
        "pages_scraped": 0,
        "files_processed": 0,
        "errors": []
    }
    
    # Add background task
    if request.scope == "all":
        # Handle all scopes separately
        for scope in ["graduate", "programs", "admin", "admissions", "study", "campus"]:
            scope_job_id = f"{scope}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            jobs[scope_job_id] = {
                "job_id": scope_job_id,
                "status": "pending",
                "scope": scope,
                "started_at": datetime.now().isoformat(),
                "pages_scraped": 0,
                "files_processed": 0,
                "errors": []
            }
            background_tasks.add_task(
                run_scraping_task,
                scope_job_id,
                scope,
                request.max_pages,
                request.incremental,
                request.download_files
            )
    else:
        background_tasks.add_task(
            run_scraping_task,
            job_id,
            request.scope,
            request.max_pages,
            request.incremental,
            request.download_files
        )
    
    logger.info(f"Created job {job_id} for scope: {request.scope}")
    
    return ScrapeResponse(
        job_id=job_id,
        status="pending",
        message=f"Scraping job started for scope: {request.scope}",
        started_at=jobs[job_id]["started_at"]
    )

@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """
    Get status of a scraping job
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobStatus(**jobs[job_id])

@router.get("/jobs", response_model=List[JobStatus])
async def list_jobs(limit: int = 50):
    """
    List all scraping jobs
    """
    job_list = list(jobs.values())
    # Sort by started_at descending
    job_list.sort(key=lambda x: x["started_at"], reverse=True)
    return [JobStatus(**job) for job in job_list[:limit]]

@router.get("/stats")
async def get_database_stats():
    """
    Get database statistics
    """
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Total pages
        cursor.execute("SELECT COUNT(*) as count FROM pages")
        total_pages = cursor.fetchone()["count"]
        
        # Total files
        cursor.execute("SELECT COUNT(*) as count FROM files")
        total_files = cursor.fetchone()["count"]
        
        # URLs by content type
        cursor.execute("""
            SELECT content_type, COUNT(*) as count 
            FROM urls 
            GROUP BY content_type
        """)
        urls_by_type = {row["content_type"]: row["count"] for row in cursor.fetchall()}
        
        # Active URLs
        cursor.execute("SELECT COUNT(*) as count FROM urls WHERE is_active = 1")
        active_urls = cursor.fetchone()["count"]
        
        # Recent scrapes
        cursor.execute("""
            SELECT DATE(last_scraped) as date, COUNT(*) as count 
            FROM pages 
            WHERE last_scraped IS NOT NULL 
            GROUP BY DATE(last_scraped) 
            ORDER BY date DESC 
            LIMIT 7
        """)
        recent_scrapes = [
            {"date": str(row["date"]), "count": row["count"]} 
            for row in cursor.fetchall()
        ]
        
        cursor.execute("SELECT MAX(last_scraped) as last_updated FROM pages")
        row = cursor.fetchone()
        last_updated_dt = row["last_updated"] if row else None
        last_updated = last_updated_dt.isoformat() if last_updated_dt else None

        now = datetime.now()
        days_ahead = 7 - now.weekday()  # Monday = 0
        if days_ahead <= 0:
            days_ahead += 7
        next_monday = (now + timedelta(days=days_ahead)).replace(
            hour=3, minute=0, second=0, microsecond=0
        )
        next_scheduled = next_monday.isoformat()

        cursor.close()
        conn.close()
        
        return {
            "total_pages": total_pages,
            "total_files": total_files,
            "urls_by_type": urls_by_type,
            "active_urls": active_urls,
            "recent_scrapes": recent_scrapes,
            "last_updated": last_updated,
            "next_scheduled": next_scheduled,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/jobs/{job_id}")
async def clear_job(job_id: str):
    """
    Clear a job from memory
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    del jobs[job_id]
    return {"message": f"Job {job_id} cleared"}

@router.delete("/jobs")
async def clear_all_jobs():
    """
    Clear all completed/failed jobs from memory
    """
    cleared = 0
    for job_id in list(jobs.keys()):
        if jobs[job_id]["status"] in ["completed", "failed"]:
            del jobs[job_id]
            cleared += 1
    
    return {
        "message": f"Cleared {cleared} jobs",
        "remaining": len(jobs)
    }
