"""Weekly auto-refresh scheduler."""

import logging

from apscheduler.schedulers.background import (
    BackgroundScheduler,
)
from data_collector.crawler.site_crawler import (
    UnifiedDalScraper,
)

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def run_weekly_scrape():
    """Execute a full scrape of all scopes."""
    logger.info("Weekly auto-refresh started")
    try:
        scraper = UnifiedDalScraper()
        scraper.run()
        logger.info("Weekly auto-refresh completed")
    except Exception as exc:
        logger.error("Weekly refresh failed: %s", exc)


def start_scheduler():
    """Register the weekly cron job"""
    job = run_weekly_scrape
    scheduler.add_job(
        job,
        trigger="cron",
        day_of_week="mon",
        hour=3,
        id="weekly_scrape",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started (Monday 3 AM)")
