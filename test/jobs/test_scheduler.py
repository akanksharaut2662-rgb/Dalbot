"""
TDD tests for Weekly auto-refresh scheduler.
The app must start an APScheduler cron job that triggers a scrape every Monday
at 3 AM, so data refreshes automatically without user interaction.

Run: python -m unittest discover -s test -p "test_scheduler.py" -v
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import app_api.jobs.scheduler as sched_mod


class TestSchedulerSetup(unittest.TestCase):
    """app_api.jobs.scheduler must configure a weekly refresh job via APScheduler."""

    def test_scheduler_instance_exists(self):
        from apscheduler.schedulers.background import BackgroundScheduler
        self.assertIsInstance(sched_mod.scheduler, BackgroundScheduler)

    def test_start_scheduler_adds_weekly_cron_job(self):
        mock_scheduler = MagicMock()
        with patch.object(sched_mod, "scheduler", mock_scheduler):
            sched_mod.start_scheduler()

        mock_scheduler.add_job.assert_called_once()
        call_kwargs = mock_scheduler.add_job.call_args[1]
        self.assertEqual(call_kwargs.get("trigger"), "cron")
        self.assertEqual(call_kwargs.get("day_of_week"), "mon")
        self.assertEqual(call_kwargs.get("hour"), 3)

    def test_start_scheduler_starts_the_scheduler(self):
        mock_scheduler = MagicMock()
        with patch.object(sched_mod, "scheduler", mock_scheduler):
            sched_mod.start_scheduler()

        mock_scheduler.start.assert_called_once()


class TestScheduledScrapeJob(unittest.TestCase):
    """The scheduled job function must trigger a scrape via the crawler."""

    @patch("app_api.jobs.scheduler.UnifiedDalScraper")
    def test_run_weekly_scrape_calls_scraper(self, mock_scraper_cls):
        mock_scraper = MagicMock()
        mock_scraper_cls.return_value = mock_scraper

        sched_mod.run_weekly_scrape()

        mock_scraper_cls.assert_called_once()
        mock_scraper.run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
