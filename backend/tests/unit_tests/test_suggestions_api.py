"""
RED phase: test written before implementation exists
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../..")))

import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_suggestions_returns_three_questions():
    """POST /suggestions should return a list of 3 follow-up questions."""
    with patch("app_api.routes.suggestions.generate_answer") as mock_llm:
        mock_llm.return_value = "What are the fees for MACS?\nWhen is the application deadline?\nIs MACS available online?"
        
        response = client.post("/suggestions", json={
            "user_query": "Tell me about MACS program",
            "bot_response": "MACS is a Master of Applied Computer Science program at Dalhousie."
        })

    assert response.status_code == 200
    data = response.json()
    assert "suggestions" in data
    assert isinstance(data["suggestions"], list)
    assert len(data["suggestions"]) == 3
    for q in data["suggestions"]:
        assert "?" in q