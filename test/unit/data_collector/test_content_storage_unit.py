import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import mysql.connector

from data_collector.files import content_storage


def test_store_page_updates_existing_records():
    page_data = {
        "url": "https://x/page",
        "title": "T",
        "headings": ["H1"],
        "main_content": ["C1"],
        "links": ["https://x/a"],
    }

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), (99,)]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.files.content_storage.get_connection", return_value=mock_conn):
        ok = content_storage.store_page(page_data)

    assert ok is True
    assert mock_conn.commit.called
    assert mock_cursor.close.called
    assert mock_conn.close.called


def test_store_page_inserts_new_records():
    page_data = {
        "url": "https://x/new",
        "title": "New",
        "headings": [],
        "main_content": ["Body"],
        "links": [],
    }

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [None, None]
    mock_cursor.lastrowid = 123
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.files.content_storage.get_connection", return_value=mock_conn):
        ok = content_storage.store_page(page_data)

    assert ok is True
    assert mock_conn.commit.called


def test_store_page_mysql_error_rolls_back():
    page_data = {"url": "https://x/err"}

    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = mysql.connector.Error("db")
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.files.content_storage.get_connection", return_value=mock_conn):
        ok = content_storage.store_page(page_data)

    assert ok is False
    assert mock_conn.rollback.called


def test_import_json_to_db_success_and_failures(tmp_path):
    json_file = tmp_path / "pages.json"
    payload = {
        "scope": "programs",
        "pages": [{"url": "https://x/1"}, {"url": "https://x/2"}],
    }
    json_file.write_text(json.dumps(payload), encoding="utf-8")

    with patch("data_collector.files.content_storage.store_page", side_effect=[True, False]):
        count = content_storage.import_json_to_db(str(json_file))
    assert count == 1

    missing_count = content_storage.import_json_to_db(str(tmp_path / "missing.json"))
    assert missing_count == 0

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{bad", encoding="utf-8")
    assert content_storage.import_json_to_db(str(bad_json)) == 0


def test_import_all_scopes_and_missing_dir(tmp_path):
    for scope in ["graduate", "programs", "admin", "admissions", "study", "campus"]:
        (tmp_path / f"{scope}_pages_content.json").write_text(json.dumps({"pages": []}), encoding="utf-8")

    with patch("data_collector.files.content_storage.import_json_to_db", return_value=3):
        results = content_storage.import_all_scopes(str(tmp_path))

    assert all(v == 3 for v in results.values())

    assert content_storage.import_all_scopes(str(tmp_path / "does_not_exist")) == {}


def test_get_stats_success_and_error():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), (8,)]
    mock_cursor.fetchall.return_value = [("page", 9), ("file", 1)]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.files.content_storage.get_connection", return_value=mock_conn):
        content_storage.get_stats()

    mock_cursor_error = MagicMock()
    mock_cursor_error.execute.side_effect = mysql.connector.Error("db")
    mock_conn_error = MagicMock()
    mock_conn_error.cursor.return_value = mock_cursor_error

    with patch("data_collector.files.content_storage.get_connection", return_value=mock_conn_error):
        content_storage.get_stats()
