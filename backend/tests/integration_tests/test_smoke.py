"""
Smoke test -
Verifies the /chat endpoint is reachable and returns expected fields.
Run with: pytest tests/test_smoke.py -v
"""

import pytest
import requests

BASE_URL = "http://localhost:8000"


def test_health_check():
    """Root endpoint should return running status."""
    res = requests.get(f"{BASE_URL}/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "running"

def test_chat_returns_text_and_sources():
    """POST /chat with a basic query should return text and sources fields."""
    payload = {"message": "What programs does Dalhousie offer?"}
    res = requests.post(f"{BASE_URL}/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "text" in data, "Response missing 'text' field"
    assert "sources" in data, "Response missing 'sources' field"
    assert isinstance(data["text"], str)
    assert isinstance(data["sources"], list)
    assert len(data["text"]) > 0, "Response text should not be empty"


def test_chat_empty_message_returns_400():
    """Empty message should return HTTP 400."""
    payload = {"message": ""}
    res = requests.post(f"{BASE_URL}/chat", json=payload)
    assert res.status_code == 400


def test_chat_with_category_filter():
    """Category filter should be accepted without error."""
    payload = {
        "message": "How do I apply to Dalhousie?",
        "category": "Admissions"
    }
    res = requests.post(f"{BASE_URL}/chat", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert "text" in data    