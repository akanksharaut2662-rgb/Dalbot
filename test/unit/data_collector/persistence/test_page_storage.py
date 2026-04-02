import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import mysql.connector

from data_collector.persistence import page_storage
import pytest

PAGE_STORAGE_PATH = "data_collector.persistence.page_storage"
EXISTING_URL_ID = 10
EXISTING_PAGE_ID = 99
NEW_PAGE_ID = 123
TOTAL_PAGES = 10
TOTAL_FILES = 8
PAGE_TYPE_COUNT = 9

@pytest.mark.unit
def test_store_page_updates():
    page_data = {
        "url": "https://x/page",
        "title": "T",
        "headings": ["H1"],
        "main_content": ["C1"],
        "links": ["https://x/a"],
    }

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [
        (EXISTING_URL_ID,),
        (EXISTING_PAGE_ID,),
    ]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{PAGE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        ok = page_storage.store_page(page_data)

    assert ok is True
    assert mock_conn.commit.called
    assert mock_cursor.close.called
    assert mock_conn.close.called

@pytest.mark.unit
def test_store_page_inserts():
    page_data = {
        "url": "https://x/new",
        "title": "New",
        "headings": [],
        "main_content": ["Body"],
        "links": [],
    }

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [None, None]
    mock_cursor.lastrowid = NEW_PAGE_ID
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{PAGE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        ok = page_storage.store_page(page_data)

    assert ok is True
    assert mock_conn.commit.called

@pytest.mark.unit
def test_store_page_mysql_error():
    page_data = {"url": "https://x/err"}

    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = mysql.connector.Error("db")
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{PAGE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        ok = page_storage.store_page(page_data)

    assert ok is False
    assert mock_conn.rollback.called

@pytest.mark.unit
def test_import_json_outcomes(tmp_path):
    json_file = tmp_path / "pages.json"
    payload = {
        "scope": "programs",
        "pages": [{"url": "https://x/1"}, {"url": "https://x/2"}],
    }
    json_file.write_text(json.dumps(payload), encoding="utf-8")

    with patch(f"{PAGE_STORAGE_PATH}.store_page", side_effect=[True, False]):
        count = page_storage.import_json_to_db(str(json_file))
    assert count == 1

    missing_count = page_storage.import_json_to_db(str(tmp_path / "missing.json"))
    assert missing_count == 0

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{bad", encoding="utf-8")
    assert page_storage.import_json_to_db(str(bad_json)) == 0

@pytest.mark.unit
def test_import_scopes_outcomes(tmp_path):
    scopes = [
        "graduate",
        "programs",
        "admin",
        "admissions",
        "study",
        "campus",
    ]
    for scope in scopes:
        scope_file = tmp_path / f"{scope}_pages_content.json"
        scope_file.write_text(json.dumps({"pages": []}), encoding="utf-8")

    with patch(f"{PAGE_STORAGE_PATH}.import_json_to_db", return_value=3):
        results = page_storage.import_all_scopes(str(tmp_path))

    assert all(v == 3 for v in results.values())

    assert page_storage.import_all_scopes(str(tmp_path / "does_not_exist")) == {}

@pytest.mark.unit
def test_get_stats_outcomes():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [
        (TOTAL_PAGES,),
        (TOTAL_FILES,),
    ]
    mock_cursor.fetchall.return_value = [
        ("page", PAGE_TYPE_COUNT),
        ("file", 1),
    ]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{PAGE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        page_storage.get_stats()

    mock_cursor_error = MagicMock()
    mock_cursor_error.execute.side_effect = mysql.connector.Error("db")
    mock_conn_error = MagicMock()
    mock_conn_error.cursor.return_value = mock_cursor_error

    with patch(f"{PAGE_STORAGE_PATH}.get_connection", return_value=mock_conn_error):
        page_storage.get_stats()
