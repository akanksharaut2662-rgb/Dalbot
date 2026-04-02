FILE_SIZE = 123
HTTP_FORBIDDEN = 403
HTTP_OK = 200
HTTP_BAD_REQUEST = 400
HTTP_NOT_FOUND = 404
HTTP_INTERNAL_ERROR = 500
TOTAL_PAGES = 5
TOTAL_FILES = 2
COUNT_4 = 4
COUNT_3 = 3
MAX_PAGES = 10
JOB_ID_PREFIX = "programs_"

from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app_api.tasks.scraping import ScrapeConfig
from app_api.routes import crawler as crawler_api
import pytest

@pytest.mark.unit
def _build_client():
    app = FastAPI()
    app.include_router(crawler_api.router)
    return TestClient(app)

@pytest.mark.unit
def test_scrape_rejects_key(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    res = client.post(
        "/crawler/scrape",
        json={"scope": "programs"},
        headers={"X-Admin-Key": "wrong"},
    )

    assert res.status_code == HTTP_FORBIDDEN

@pytest.mark.unit
def test_scrape_accepts_valid_key(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    with patch("app_api.routes.crawler.run_scraping_task", return_value=None):
        res = client.post(
            "/crawler/scrape",
            json={
                "scope": "programs",
                "max_pages": MAX_PAGES
            },
            headers={"X-Admin-Key": "secret"},
)

    assert res.status_code == HTTP_OK
    body = res.json()
    assert body["status"] == "pending"
    assert body["job_id"].startswith(JOB_ID_PREFIX)

@pytest.mark.unit
def test_scrape_invalid_scope(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    res = client.post(
        "/crawler/scrape",
        json={"scope": "invalid"},
        headers={"X-Admin-Key": "secret"},
    )

    assert res.status_code == HTTP_BAD_REQUEST

@pytest.mark.unit
def test_job_endpoints_and_clear(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "secret")
    client = _build_client()

    with patch("app_api.routes.crawler.run_scraping_task", return_value=None):
        create = client.post(
            "/crawler/scrape",
            json={"scope": "programs"},
            headers={"X-Admin-Key": "secret"},
        )
    job_id = create.json()["job_id"]

    status = client.get(f"/crawler/jobs/{job_id}")
    assert status.status_code == HTTP_OK
    assert status.json()["job_id"] == job_id

    listing = client.get("/crawler/jobs")
    assert listing.status_code == HTTP_OK
    assert isinstance(listing.json(), list)

    clear = client.delete(f"/crawler/jobs/{job_id}")
    assert clear.status_code == HTTP_OK

    missing = client.get(f"/crawler/jobs/{job_id}")
    assert missing.status_code == HTTP_NOT_FOUND

@pytest.mark.unit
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

    assert res.status_code == HTTP_OK
    assert "run" in crawler_api.jobs
    assert "done" not in crawler_api.jobs

@pytest.mark.unit
def test_db_stats_ok_err():
    client = _build_client()
    mock_cursor = MagicMock()
    page_count = {"count": TOTAL_PAGES}
    file_count = {"count": TOTAL_FILES}
    count4 = {"count": COUNT_4}
    last_update = {"val": None}

    mock_cursor.fetchone.side_effect = [
        page_count,
        file_count,
        count4,
        last_update,
    ]
    mock_cursor.fetchall.side_effect = [
        [
            {"content_type": "page", "count": TOTAL_PAGES},
            {"content_type": "file", "count": TOTAL_FILES},
        ],
        [{"date": "2026-03-20", "count": COUNT_3}],
    ]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("app_api.routes.crawler.get_connection", return_value=mock_conn):
        ok = client.get("/crawler/stats")

    assert ok.status_code == HTTP_OK
    body = ok.json()
    assert body["total_pages"] == TOTAL_PAGES
    assert body["total_files"] == TOTAL_FILES

    with patch(
        "app_api.routes.crawler.get_connection",
        side_effect=Exception("db error"),
    ):
        fail = client.get("/crawler/stats")

    assert fail.status_code == HTTP_INTERNAL_ERROR


@patch("app_api.tasks.scraping.save_to_database")
@patch("app_api.tasks.scraping.extract_text", return_value="text")
@patch("app_api.tasks.scraping.download")
@patch("app_api.tasks.scraping.store_page", return_value=True)
@patch("app_api.tasks.scraping.UnifiedDalScraper")
@pytest.mark.unit
def test_scraping_task_with_mocks(
    mock_scraper_cls,
    mock_store_page,
    mock_download,
    mock_extract,
    mock_save,
):
    job_id = "job1"
    crawler_api.jobs[job_id] = {
        "job_id": job_id, "status": "pending", "scope": "programs",
        "started_at": "t", "pages_scraped": 0,
        "files_processed": 0, "errors": [],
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
    stat_result = fake_path.stat.return_value
    stat_result.st_size = FILE_SIZE
    mock_download.return_value = fake_path

    import asyncio

    cfg = ScrapeConfig(
        scope="programs", max_pages=MAX_PAGES, incremental=True, do_files=True
    )
    asyncio.run(
        crawler_api.run_scraping_task(job_id, cfg, crawler_api.jobs)
    )

    assert crawler_api.jobs[job_id]["status"] == "completed"
    assert crawler_api.jobs[job_id]["pages_scraped"] == 1
    assert crawler_api.jobs[job_id]["files_processed"] == 1

@pytest.mark.unit
@patch("app_api.tasks.scraping.UnifiedDalScraper", side_effect=Exception("boom"))
def test_scraping_task_sets_failed(_mock_scraper):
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

    cfg = ScrapeConfig(
        scope="programs", max_pages=MAX_PAGES, incremental=True, do_files=True
    )
    asyncio.run(
        crawler_api.run_scraping_task(job_id, cfg, crawler_api.jobs)
    )

    assert crawler_api.jobs[job_id]["status"] == "failed"
    assert crawler_api.jobs[job_id]["errors"]