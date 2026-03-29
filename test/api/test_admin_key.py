"""
TDD tests for Admin Key protection on POST /crawler/scrape.
The scrape endpoint must require a valid X-Admin-Key header that matches
the ADMIN_KEY environment variable. Requests without it get 403.

"""

import sys
import os
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


class TestAdminKeyProtection(unittest.TestCase):
    """POST /crawler/scrape must require a valid X-Admin-Key header."""

    @patch("app_api.routes.crawler.run_scraping_task")
    @patch.dict(os.environ, {"ADMIN_KEY": "secret123"})
    def test_scrape_without_key_returns_403(self, mock_task):
        response = client.post("/crawler/scrape", json={"scope": "graduate"})
        self.assertEqual(response.status_code, 403)

    @patch("app_api.routes.crawler.run_scraping_task")
    @patch.dict(os.environ, {"ADMIN_KEY": "secret123"})
    def test_scrape_with_wrong_key_returns_403(self, mock_task):
        response = client.post(
            "/crawler/scrape",
            json={"scope": "graduate"},
            headers={"X-Admin-Key": "wrongkey"},
        )
        self.assertEqual(response.status_code, 403)

    @patch("app_api.routes.crawler.run_scraping_task")
    @patch.dict(os.environ, {"ADMIN_KEY": "secret123"})
    def test_scrape_with_correct_key_does_not_return_403(self, mock_task):
        response = client.post(
            "/crawler/scrape",
            json={"scope": "graduate"},
            headers={"X-Admin-Key": "secret123"},
        )
        self.assertNotEqual(response.status_code, 403)

    @patch("app_api.routes.crawler.run_scraping_task")
    @patch.dict(os.environ, {}, clear=True)
    def test_scrape_rejected_when_admin_key_not_configured(self, mock_task):
        """If ADMIN_KEY is not set in env, all scrape requests should be rejected."""
        response = client.post(
            "/crawler/scrape",
            json={"scope": "graduate"},
            headers={"X-Admin-Key": "anything"},
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
