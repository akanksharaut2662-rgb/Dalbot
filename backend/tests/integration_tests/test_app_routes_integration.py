import os
from http import HTTPStatus
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture
def client():
    # Prevent scheduler side effects during integration tests.
    with patch("api.main.start_scheduler", return_value=None):
        with TestClient(app) as test_client:
            yield test_client


# ----------------------------
# Root endpoint tests
# ----------------------------
class TestRootEndpoint:
    def test_root_endpoint_health(self, client):
        response = client.get("/")
        assert response.status_code == HTTPStatus.OK
        body = response.json()
        assert body["status"] == "running"
        assert "file_upload" in body["endpoints"]


# ----------------------------
# File endpoint tests
# ----------------------------
class TestFilesEndpoint:
    def test_save_file_endpoint_generates_chunks_when_missing(self, client):
        payload = {
            "url": "https://example.com/doc.pdf",
            "file_name": "doc.pdf",
            "file_type": ".pdf",
            "file_size": 123,       # dummy data
            "extracted_text": "alpha beta gamma",
            "chunks": [],
        }

        with patch("api.main.chunk_text", return_value=[{"chunk_index": 0, "chunk_text": "alpha", "token_count": 1}]):
            with patch("api.main.save_file_to_db", return_value=True):
                response = client.post("/files/save", json=payload)

        assert response.status_code == HTTPStatus.OK
        assert response.json() == {"success": True, "url": "https://example.com/doc.pdf"}


# ----------------------------
# Crawler endpoint tests
# ----------------------------
class TestCrawlerEndpoint:
    def test_crawler_trigger_with_admin_key(self, client, monkeypatch):
        monkeypatch.setenv("ADMIN_KEY", "secret")

        with patch("app_api.routes.crawler.run_scraping_task", return_value=None):
            trigger = client.post(
                "/crawler/scrape",
                json={
                    "scope": "programs",
                    "max_pages": 10,
                    "incremental": True,
                    "download_files": False
                },
                headers={"X-Admin-Key": "secret"},
            )

        assert trigger.status_code == HTTPStatus.OK
        job_id = trigger.json()["job_id"]

        status = client.get(f"/crawler/jobs/{job_id}")
        assert status.status_code == HTTPStatus.OK
        assert status.json()["job_id"] == job_id

    def test_save_file_generates_chunks(self, client):
        mock_cursor = MagicMock()
        mock_cursor.fetchone.side_effect = [
            {"count": 7},           # dummy data
            {"count": 2},           # dummy data
            {"count": 6},           # dummy data
            {"last_updated": None},
        ]
        mock_cursor.fetchall.side_effect = [
            [{"content_type": "page", "count": 7},  # dummy data
             {"content_type": "file", "count": 2}], # dummy data
            [{"date": "2026-03-22", "count": 4}],   # dummy data
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("app_api.routes.crawler.get_connection", return_value=mock_conn):
            response = client.get("/crawler/stats")

        TOTAL_PAGES = 7
        TOTAL_FILES = 2
        assert response.status_code == HTTPStatus.OK
        body = response.json()
        assert body["total_pages"] == TOTAL_PAGES
        assert body["total_files"] == TOTAL_FILES
        assert body["urls_by_type"]["page"] == TOTAL_PAGES


# ----------------------------
# Support endpoint tests
# ----------------------------
class TestSupportEndpoint:
    def test_support_reads_contacts_file(self, client):
        # Uses repository file at database/support_contacts.json.
        response = client.get("/support")
        assert response.status_code == HTTPStatus.OK
        body = response.json()
        assert "content" in body
        assert "DALHOUSIE SUPPORT DIRECTORY" in body["content"]