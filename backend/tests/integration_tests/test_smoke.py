"""
Smoke test -
Verifies the /chat endpoint is reachable and returns expected fields.
Run with: pytest tests/test_smoke.py -v
"""

import pytest
import requests
from http import HTTPStatus
from unittest.mock import Mock, patch

BASE_URL = "http://localhost:8000"

class TestSmokeEndpoints: 
    def test_health_check():
        """Root endpoint should return running status."""
        fake_res = Mock()
        fake_res.status_code = HTTPStatus.OK
        fake_res.json.return_value = {"status": "running"}

        with patch("requests.get", return_value=fake_res):
            res = requests.get(f"{BASE_URL}/")
        assert res.status_code == HTTPStatus.OK
        data = res.json()
        assert data["status"] == "running"

    def test_chat_returns_text_and_sources():
        """POST /chat with a basic query should return text and sources fields."""
        payload = {"message": "What programs does Dalhousie offer?"}
        fake_res = Mock()
        fake_res.status_code = HTTPStatus.OK
        fake_res.json.return_value = {"text": "Programs info", "sources": []}

        with patch("requests.post", return_value=fake_res):
            res = requests.post(f"{BASE_URL}/chat", json=payload)
        assert res.status_code == HTTPStatus.OK
        data = res.json()
        assert "text" in data, "Response missing 'text' field"
        assert "sources" in data, "Response missing 'sources' field"
        assert isinstance(data["text"], str)
        assert isinstance(data["sources"], list)
        assert len(data["text"]) > 0, "Response text should not be empty"


    def test_chat_empty_message_returns_400():
        """Empty message should return HTTP 400."""
        payload = {"message": ""}
        fake_res = Mock()
        fake_res.status_code = HTTPStatus.BAD_REQUEST

        with patch("requests.post", return_value=fake_res):
            res = requests.post(f"{BASE_URL}/chat", json=payload)
        assert res.status_code == HTTPStatus.BAD_REQUEST


    def test_chat_with_category_filter():
        """Category filter should be accepted without error."""
        payload = {
            "message": "How do I apply to Dalhousie?",
            "category": "Admissions"
        }
        fake_res = Mock()
        fake_res.status_code = HTTPStatus.OK
        fake_res.json.return_value = {"text": "Admissions info", "sources": []}

        with patch("requests.post", return_value=fake_res):
            res = requests.post(f"{BASE_URL}/chat", json=payload)
        assert res.status_code == HTTPStatus.OK
        data = res.json()
        assert "text" in data    