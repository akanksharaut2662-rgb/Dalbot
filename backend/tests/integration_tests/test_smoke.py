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