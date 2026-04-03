from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app
import pytest

HTTP_OK = 200
FILE_SIZE = 10

client = TestClient(app)

@pytest.mark.unit
def test_root_returns_status():
    res = client.get("/")
    assert res.status_code == HTTP_OK
    body = res.json()
    assert body["status"] == "running"

@pytest.mark.unit
def test_save_file_chunks():
    payload = {
        "url": "https://x/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": FILE_SIZE,
        "extracted_text": "one two three",
        "chunks": [],
    }

    with patch(
        "api.main.chunk_text",
        return_value=[{"chunk_text": "x", "chunk_index": 0, "token_count": 1}],
    ):
        with patch("api.main.save_file_to_db", return_value=True):
            res = client.post("/files/save", json=payload)

    assert res.status_code == HTTP_OK
    assert res.json()["success"] is True

@pytest.mark.unit
def test_save_file_existing():
    payload = {
        "url": "https://x/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": FILE_SIZE,
        "extracted_text": "one two three",
        "chunks": [{"chunk_text": "one", "chunk_index": 0, "token_count": 1}],
    }

    with patch("api.main.chunk_text") as chunk_mock:
        with patch("api.main.save_file_to_db", return_value=False):
            res = client.post("/files/save", json=payload)

    assert res.status_code == HTTP_OK
    assert res.json()["success"] is False
    chunk_mock.assert_not_called()