from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_root_endpoint_returns_status():
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "running"


def test_save_file_generates_chunks_when_missing():
    payload = {
        "url": "https://x/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": 10,
        "extracted_text": "one two three",
        "chunks": [],
    }

    with patch("api.main.chunk_text", return_value=[{"chunk_text": "x", "chunk_index": 0, "token_count": 1}]):
        with patch("api.main.save_file_to_db", return_value=True):
            res = client.post("/files/save", json=payload)

    assert res.status_code == 200
    assert res.json()["success"] is True


def test_save_file_uses_existing_chunks_without_rechunking():
    payload = {
        "url": "https://x/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": 10,
        "extracted_text": "one two three",
        "chunks": [{"chunk_text": "one", "chunk_index": 0, "token_count": 1}],
    }

    with patch("api.main.chunk_text") as chunk_mock:
        with patch("api.main.save_file_to_db", return_value=False):
            res = client.post("/files/save", json=payload)

    assert res.status_code == 200
    assert res.json()["success"] is False
    chunk_mock.assert_not_called()
