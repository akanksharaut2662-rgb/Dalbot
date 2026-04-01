"""Background scraping task and helpers."""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))

from data_collector.crawler.site_crawler import (
    UnifiedDalScraper,
)
from data_collector.file_processing.downloader import download
from data_collector.file_processing.extractor import (
    extract_text,
)
from data_collector.persistence.file_storage import (
    save_to_database,
)
from data_collector.persistence.page_storage import store_page

logger = logging.getLogger(__name__)


@dataclass
class ScrapeConfig:
    """Bundles scraping parameters to avoid long arg lists."""
    scope: str
    max_pages: int = 1000
    incremental: bool = True
    do_files: bool = True


def _store_pages(job_id, pages, jobs):
    """Persist scraped pages. Returns (count, errors)."""
    logger.info("[%s] Storing pages to DB...", job_id)
    stored = 0
    errors: List[str] = []
    for page in pages:
        try:
            if store_page(page):
                stored += 1
        except Exception as exc:
            url = page.get("url", "")
            msg = f"Error storing {url}: {exc}"
            logger.error("[%s] %s", job_id, msg)
            errors.append(msg)
    total = len(pages)
    logger.info("[%s] Stored %d/%d pages", job_id, stored, total)
    return stored, errors


def _process_single_file(job_id, file_link):
    """Download, extract and store one file."""
    file_url = file_link.get("file_url")
    file_type = file_link.get("file_type")

    logger.info("[%s] Downloading: %s", job_id, file_url)
    local_path = download(file_url)
    if not local_path:
        return False

    name = local_path.name
    logger.info("[%s] Extracting text: %s", job_id, name)
    text = extract_text(local_path)

    size = 0
    if local_path.exists():
        size = local_path.stat().st_size

    save_to_database(
        url=file_url,
        file_name=name,
        file_type=file_type,
        file_size=size,
        extracted_text=text,
    )
    logger.info("[%s] Processed: %s", job_id, name)
    return True


def _process_files(job_id, file_links):
    """Process all file links. Returns (count, errors)."""
    processed = 0
    errors: List[str] = []
    total = len(file_links)
    logger.info("[%s] Processing %d files...", job_id, total)
    for link in file_links:
        try:
            if _process_single_file(job_id, link):
                processed += 1
        except Exception as exc:
            url = link.get("file_url", "")
            msg = f"Error processing {url}: {exc}"
            logger.error("[%s] %s", job_id, msg)
            errors.append(msg)
    logger.info(
        "[%s] Processed %d/%d files",
        job_id, processed, total,
    )
    return processed, errors


async def run_scraping_task(
    job_id: str,
    config: ScrapeConfig,
    jobs: Dict[str, dict],
):
    """Background task: full scraping pipeline."""
    try:
        jobs[job_id]["status"] = "running"
        logger.info(
            "[%s] Starting scrape: %s",
            job_id, config.scope,
        )

        scraper = UnifiedDalScraper(
            scope=config.scope,
            max_pages=config.max_pages,
            incremental=config.incremental,
        )
        all_pages, file_links = scraper.execute()
        pg_count = len(all_pages)
        fl_count = len(file_links)
        logger.info(
            "[%s] Scraped %d pages, %d links",
            job_id, pg_count, fl_count,
        )

        pg_ok, pg_err = _store_pages(
            job_id, all_pages, jobs
        )

        fl_ok = 0
        fl_err: List[str] = []
        if config.do_files and file_links:
            fl_ok, fl_err = _process_files(
                job_id, file_links
            )

        now = datetime.now().isoformat()
        details = {
            "total_pages_found": pg_count,
            "total_files_found": fl_count,
            "pages_stored": pg_ok,
            "files_processed": fl_ok,
            "pages_failed": len(pg_err),
            "files_failed": len(fl_err),
        }
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["completed_at"] = now
        jobs[job_id]["pages_scraped"] = pg_ok
        jobs[job_id]["files_processed"] = fl_ok
        jobs[job_id]["errors"] = pg_err + fl_err
        jobs[job_id]["details"] = details
        logger.info("[%s] Job completed", job_id)

    except Exception as exc:
        logger.error(
            "[%s] Job failed: %s",
            job_id, exc, exc_info=True,
        )
        now = datetime.now().isoformat()
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["completed_at"] = now
        jobs[job_id]["errors"] = [str(exc)]
