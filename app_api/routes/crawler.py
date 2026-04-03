"""Crawler API - scraping endpoints and database stats."""

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    Header,
)
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import logging
import os
import sys
from pathlib import Path
from app_api.tasks.scraping import store_page

sys.path.append(str(Path(__file__).resolve().parents[2]))

from database.connection import get_connection
from app_api.tasks.scraping import (
    run_scraping_task,
    ScrapeConfig,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/crawler", tags=["Web Crawler"]
)

DEFAULT_JOB_LIMIT = 50
RECENT_SCRAPE_DAYS = 7
VALID_SCOPES = [
    "graduate", "programs", "admin",
    "admissions", "study", "campus", "all",
]
INDIVIDUAL_SCOPES = [
    s for s in VALID_SCOPES if s != "all"
]
DONE_STATUSES = ("completed", "failed")

jobs: Dict[str, dict] = {}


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
    status: str
    scope: str
    started_at: str
    completed_at: Optional[str] = None
    pages_scraped: int = 0
    files_processed: int = 0
    errors: List[str] = []
    details: Optional[Dict] = None


def _new_job(job_id, scope):
    """Create a pending job record."""
    jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "scope": scope,
        "started_at": datetime.now().isoformat(),
        "pages_scraped": 0,
        "files_processed": 0,
        "errors": [],
    }


def _next_monday_3am():
    """ISO timestamp of the coming Monday 03:00."""
    now = datetime.now()
    ahead = RECENT_SCRAPE_DAYS - now.weekday()
    if ahead <= 0:
        ahead += RECENT_SCRAPE_DAYS
    dt = now + timedelta(days=ahead)
    dt = dt.replace(hour=3, minute=0, second=0, microsecond=0)
    return dt.isoformat()


@router.post("/scrape", response_model=ScrapeResponse)
async def trigger_scrape(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    x_admin_key: Optional[str] = Header(None),
):
    """Trigger web scraping for a scope."""
    key = os.getenv("ADMIN_KEY", "").strip()
    if not key or x_admin_key != key:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: bad admin key",
        )

    if request.scope not in VALID_SCOPES:
        joined = ", ".join(VALID_SCOPES)
        msg = f"Invalid scope. Use: {joined}"
        raise HTTPException(status_code=400, detail=msg)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    job_id = f"{request.scope}_{ts}"
    _new_job(job_id, request.scope)

    if request.scope == "all":
        for scope in INDIVIDUAL_SCOPES:
            sid = f"{scope}_{ts}"
            _new_job(sid, scope)
            cfg = ScrapeConfig(
                scope=scope,
                max_pages=request.max_pages,
                incremental=request.incremental,
                do_files=request.download_files,
            )
            background_tasks.add_task(
                run_scraping_task, sid, cfg, jobs,
            )
    else:
        cfg = ScrapeConfig(
            scope=request.scope,
            max_pages=request.max_pages,
            incremental=request.incremental,
            do_files=request.download_files,
        )
        background_tasks.add_task(
            run_scraping_task, job_id, cfg, jobs,
        )

    logger.info("Created job %s", job_id)
    started = jobs[job_id]["started_at"]
    note = f"Scraping started for: {request.scope}"
    return ScrapeResponse(
        job_id=job_id,
        status="pending",
        message=note,
        started_at=started,
    )


@router.get(
    "/jobs/{job_id}", response_model=JobStatus
)
async def get_job_status(job_id: str):
    """Get status of a scraping job."""
    if job_id not in jobs:
        raise HTTPException(
            status_code=404, detail="Job not found"
        )
    return JobStatus(**jobs[job_id])


@router.get("/jobs", response_model=List[JobStatus])
async def list_jobs(limit: int = DEFAULT_JOB_LIMIT):
    """List all scraping jobs."""
    items = list(jobs.values())
    items.sort(
        key=lambda x: x["started_at"], reverse=True
    )
    return [JobStatus(**j) for j in items[:limit]]


@router.delete("/jobs/{job_id}")
async def clear_job(job_id: str):
    """Clear a job from memory."""
    if job_id not in jobs:
        raise HTTPException(
            status_code=404, detail="Job not found"
        )
    del jobs[job_id]
    return {"message": f"Job {job_id} cleared"}


@router.delete("/jobs")
async def clear_all_jobs():
    """Clear finished jobs from memory."""
    cleared = 0
    for jid in list(jobs.keys()):
        if jobs[jid]["status"] in DONE_STATUSES:
            del jobs[jid]
            cleared += 1
    return {
        "message": f"Cleared {cleared} jobs",
        "remaining": len(jobs),
    }


def _count_table(cur, table: str) -> int:
    """Return row count for a given table."""
    cur.execute(f"SELECT COUNT(*) as count FROM {table}")
    return cur.fetchone()["count"]


def _active_url_count(cur) -> int:
    """Count active URLs."""
    cur.execute(
        "SELECT COUNT(*) as count "
        "FROM urls WHERE is_active = 1"
    )
    return cur.fetchone()["count"]


def _urls_by_content_type(cur) -> Dict:
    """Group URL counts by content_type."""
    cur.execute(
        "SELECT content_type, COUNT(*) as count "
        "FROM urls GROUP BY content_type"
    )
    return {
        r["content_type"]: r["count"]
        for r in cur.fetchall()
    }


def _recent_scrapes(cur, limit: int) -> List[Dict]:
    """Return recent daily scrape counts."""
    cur.execute(
        "SELECT DATE(last_scraped) as date, "
        "COUNT(*) as count FROM pages "
        "WHERE last_scraped IS NOT NULL "
        "GROUP BY DATE(last_scraped) "
        "ORDER BY date DESC LIMIT %s",
        (limit,),
    )
    return [
        {"date": str(r["date"]), "count": r["count"]}
        for r in cur.fetchall()
    ]


def _last_updated_iso(cur) -> Optional[str]:
    """ISO timestamp of the most recent scrape."""
    cur.execute(
        "SELECT MAX(last_scraped) as val FROM pages"
    )
    row = cur.fetchone()
    val = row["val"] if row else None
    return val.isoformat() if val else None


@router.get("/stats")
async def get_database_stats():
    """Get database statistics."""
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        stats = {
            "total_pages": _count_table(cur, "pages"),
            "total_files": _count_table(cur, "files"),
            "urls_by_type": _urls_by_content_type(cur),
            "active_urls": _active_url_count(cur),
            "recent_scrapes": _recent_scrapes(
                cur, RECENT_SCRAPE_DAYS
            ),
            "last_updated": _last_updated_iso(cur),
            "next_scheduled": _next_monday_3am(),
            "timestamp": datetime.now().isoformat(),
        }

        cur.close()
        conn.close()
        return stats

    except Exception as exc:
        logger.error("Stats error: %s", exc)
        raise HTTPException(
            status_code=500, detail=str(exc)
        ) from exc
