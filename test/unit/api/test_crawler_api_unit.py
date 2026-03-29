import os
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app_api.routes import crawler as crawler_api


def _build_client():
    app = FastAPI()
    app.include_router(crawler_api.router)
    return TestClient(app)


def test_trigger_scrape_rejects_invalid_admin_key(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    res = client.post("/crawler/scrape", json={"scope": "programs"}, headers={"X-Admin-Key": "wrong"})

    assert res.status_code == 403


def test_trigger_scrape_accepts_valid_admin_key_and_schedules_task(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    with patch("app_api.routes.crawler.run_scraping_task", return_value=None):
        res = client.post("/crawler/scrape", json={"scope": "programs", "max_pages": 10}, headers={"X-Admin-Key": "secret"})

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "pending"
    assert body["job_id"].startswith("programs_")


def test_trigger_scrape_invalid_scope(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    res = client.post("/crawler/scrape", json={"scope": "invalid"}, headers={"X-Admin-Key": "secret"})

    assert res.status_code == 400


def test_job_endpoints_and_clear_job(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    with patch("app_api.routes.crawler.run_scraping_task", return_value=None):
        create = client.post("/crawler/scrape", json={"scope": "programs"}, headers={"X-Admin-Key": "secret"})
    job_id = create.json()["job_id"]

    status = client.get(f"/crawler/jobs/{job_id}")
    assert status.status_code == 200
    assert status.json()["job_id"] == job_id

    listing = client.get("/crawler/jobs")
    assert listing.status_code == 200
    assert isinstance(listing.json(), list)

    clear = client.delete(f"/crawler/jobs/{job_id}")
    assert clear.status_code == 200

    missing = client.get(f"/crawler/jobs/{job_id}")
    assert missing.status_code == 404


def test_clear_all_jobs():
    client = _build_client()
    crawler_api.jobs["done"] = {
        "job_id": "done",
        "status": "completed",
        "scope": "programs",
        "started_at": "t",
        "pages_scraped": 1,
        "files_processed": 0,
        "errors": [],
    }
    crawler_api.jobs["run"] = {
        "job_id": "run",
        "status": "running",
        "scope": "programs",
        "started_at": "t",
        "pages_scraped": 0,
        "files_processed": 0,
        "errors": [],
    }

    res = client.delete("/crawler/jobs")

    assert res.status_code == 200
    assert "run" in crawler_api.jobs
    assert "done" not in crawler_api.jobs


def test_get_database_stats_success_and_error():
    client = _build_client()

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [
        {"count": 5},
        {"count": 2},
        {"count": 4},
        {"last_updated": None},
    ]
    mock_cursor.fetchall.side_effect = [
        [{"content_type": "page", "count": 5}, {"content_type": "file", "count": 2}],
        [{"date": "2026-03-20", "count": 3}],
    ]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("app_api.routes.crawler.get_connection", return_value=mock_conn):
        ok = client.get("/crawler/stats")

    assert ok.status_code == 200
    body = ok.json()
    assert body["total_pages"] == 5
    assert body["total_files"] == 2

    with patch("app_api.routes.crawler.get_connection", side_effect=Exception("db error")):
        fail = client.get("/crawler/stats")

    assert fail.status_code == 500


@patch("app_api.routes.crawler.save_to_database")
@patch("app_api.routes.crawler.extract_text", return_value="text")
@patch("app_api.routes.crawler.download")
@patch("app_api.routes.crawler.store_page", return_value=True)
@patch("app_api.routes.crawler.UnifiedDalScraper")
def test_run_scraping_task_with_mocks(mock_scraper_cls, mock_store_page, mock_download, mock_extract, mock_save):
    job_id = "job1"
    crawler_api.jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "scope": "programs",
        "started_at": "t",
        "pages_scraped": 0,
        "files_processed": 0,
        "errors": [],
    }

    fake_scraper = MagicMock()
    fake_scraper.execute.return_value = (
        [{"url": "https://x/page"}],
        [{"file_url": "https://x/file.pdf", "file_type": ".pdf"}],
    )
    mock_scraper_cls.return_value = fake_scraper

    fake_path = MagicMock()
    fake_path.name = "file.pdf"
    fake_path.exists.return_value = True
    fake_path.stat.return_value.st_size = 123
    mock_download.return_value = fake_path

    import asyncio

    asyncio.run(crawler_api.run_scraping_task(job_id, "programs", 10, True, True))

    assert crawler_api.jobs[job_id]["status"] == "completed"
    assert crawler_api.jobs[job_id]["pages_scraped"] == 1
    assert crawler_api.jobs[job_id]["files_processed"] == 1


@patch("app_api.routes.crawler.UnifiedDalScraper", side_effect=Exception("boom"))
def test_run_scraping_task_failure_sets_failed(_mock_scraper):
    job_id = "job_fail"
    crawler_api.jobs[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "scope": "programs",
        "started_at": "t",
        "pages_scraped": 0,
        "files_processed": 0,
        "errors": [],
    }

    import asyncio

    asyncio.run(crawler_api.run_scraping_task(job_id, "programs", 10, True, False))

    assert crawler_api.jobs[job_id]["status"] == "failed"
    assert crawler_api.jobs[job_id]["errors"]
