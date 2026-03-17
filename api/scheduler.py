"""
Weekly auto-refresh scheduler.
Uses APScheduler to trigger a full scrape every Monday at 3 AM so the
knowledge database stays current without manual intervention.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from data_collector.crawler.site_crawler import UnifiedDalScraper
from database.connection import get_connection

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def run_weekly_scrape():
    """Execute a full scrape of all scopes. Called by the cron trigger."""
    logger.info("Weekly auto-refresh started")
    try:
        scraper = UnifiedDalScraper()
        scraper.run()
        logger.info("Weekly auto-refresh completed")
    except Exception as e:
        logger.error(f"Weekly auto-refresh failed: {e}", exc_info=True)


def start_scheduler():
    """Register the weekly cron job and start the scheduler."""
    scheduler.add_job(
        run_weekly_scrape,
        trigger="cron",
        day_of_week="mon",
        hour=3,
        id="weekly_scrape",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started -- weekly scrape scheduled for Monday 3 AM")
