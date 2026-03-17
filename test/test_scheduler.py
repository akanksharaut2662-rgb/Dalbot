"""
TDD tests for Feature 2: Weekly auto-refresh scheduler.
The app must start an APScheduler cron job that triggers a scrape every Monday
at 3 AM, so data refreshes automatically without user interaction.

Run: python -m unittest discover -s test -p "test_scheduler.py" -v
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


class TestSchedulerSetup(unittest.TestCase):
    """api.main must configure a weekly refresh job via APScheduler."""

    @patch("api.scheduler.BackgroundScheduler")
    def test_scheduler_module_creates_background_scheduler(self, mock_cls):
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance

        from importlib import reload
        import api.scheduler as sched_mod
        reload(sched_mod)

        mock_cls.assert_called_once()

    @patch("api.scheduler.BackgroundScheduler")
    def test_scheduler_adds_weekly_cron_job(self, mock_cls):
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance

        from importlib import reload
        import api.scheduler as sched_mod
        reload(sched_mod)

        sched_mod.start_scheduler()

        mock_instance.add_job.assert_called_once()
        call_kwargs = mock_instance.add_job.call_args
        self.assertEqual(call_kwargs[1].get("trigger"), "cron")
        self.assertEqual(call_kwargs[1].get("day_of_week"), "mon")
        self.assertEqual(call_kwargs[1].get("hour"), 3)

    @patch("api.scheduler.BackgroundScheduler")
    def test_scheduler_is_started(self, mock_cls):
        mock_instance = MagicMock()
        mock_cls.return_value = mock_instance

        from importlib import reload
        import api.scheduler as sched_mod
        reload(sched_mod)

        sched_mod.start_scheduler()

        mock_instance.start.assert_called_once()


class TestScheduledScrapeJob(unittest.TestCase):
    """The scheduled job function must trigger a scrape via the crawler."""

    @patch("api.scheduler.get_connection")
    @patch("api.scheduler.UnifiedDalScraper")
    def test_run_weekly_scrape_calls_scraper(self, mock_scraper_cls, mock_conn):
        mock_scraper = MagicMock()
        mock_scraper_cls.return_value = mock_scraper

        from importlib import reload
        import api.scheduler as sched_mod
        reload(sched_mod)

        sched_mod.run_weekly_scrape()

        mock_scraper_cls.assert_called_once()
        mock_scraper.run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
