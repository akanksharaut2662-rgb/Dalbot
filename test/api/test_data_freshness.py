"""
TDD tests for Data Freshness feature.

"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def _make_mock_cursor(fetchone_values, fetchall_values):
    """Build a mock DB cursor with queued return values."""
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = list(fetchone_values)
    mock_cursor.fetchall.side_effect = list(fetchall_values)
    return mock_cursor


class TestStatsLastUpdated(unittest.TestCase):
    """GET /crawler/stats must include last_updated and next_scheduled."""

    @patch("app_api.routes.crawler.get_connection")
    def test_stats_has_last_updated(self, mock_conn):
        mock_cursor = _make_mock_cursor(
            fetchone_values=[
                {"count": 10},
                {"count": 5},
                {"count": 8},
                {"last_updated": datetime(2026, 3, 10, 14, 30)},
            ],
            fetchall_values=[
                [{"content_type": "page", "count": 10}],
                [{"date": "2026-03-10", "count": 10}],
            ],
        )
        conn = mock_conn.return_value
        conn.cursor.return_value = mock_cursor

        response = client.get("/crawler/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("last_updated", data)
        self.assertIsNotNone(data["last_updated"])

    @patch("app_api.routes.crawler.get_connection")
    def test_stats_has_next_scheduled(self, mock_conn):
        mock_cursor = _make_mock_cursor(
            fetchone_values=[
                {"count": 10},
                {"count": 5},
                {"count": 8},
                {"last_updated": datetime(2026, 3, 10, 14, 30)},
            ],
            fetchall_values=[
                [{"content_type": "page", "count": 10}],
                [{"date": "2026-03-10", "count": 10}],
            ],
        )
        conn = mock_conn.return_value
        conn.cursor.return_value = mock_cursor

        response = client.get("/crawler/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("next_scheduled", data)
        self.assertIsNotNone(data["next_scheduled"])

    @patch("app_api.routes.crawler.get_connection")
    def test_last_updated_none(self, mock_conn):
        mock_cursor = _make_mock_cursor(
            fetchone_values=[
                {"count": 0},
                {"count": 0},
                {"count": 0},
                {"last_updated": None},
            ],
            fetchall_values=[[], []],
        )
        conn = mock_conn.return_value
        conn.cursor.return_value = mock_cursor

        response = client.get("/crawler/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsNone(data["last_updated"])

    @patch("app_api.routes.crawler.get_connection")
    def test_next_sched_always_present(self, mock_conn):
        """next_scheduled should appear even when there are no scrapes yet."""
        mock_cursor = _make_mock_cursor(
            fetchone_values=[
                {"count": 0},
                {"count": 0},
                {"count": 0},
                {"last_updated": None},
            ],
            fetchall_values=[[], []],
        )
        conn = mock_conn.return_value
        conn.cursor.return_value = mock_cursor

        response = client.get("/crawler/stats")
        data = response.json()
        self.assertIn("next_scheduled", data)
        self.assertIsNotNone(data["next_scheduled"])


if __name__ == "__main__":
    unittest.main()
