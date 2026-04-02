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
from http import HTTPStatus

client = TestClient(app)

EXPECTED_NUM_QUESTIONS = 3 # dummy data

@pytest.mark.unit
def test_suggestions_returns_three_questions():
    MOCK_LLM_RESPONSE = (
        "What are the fees for MACS?\n"
        "When is the application deadline?\n"
        "Is MACS available online?"
    )
    with patch("app_api.routes.suggestions.generate_answer") as mock_llm:
        mock_llm.return_value = MOCK_LLM_RESPONSE
        
        response = client.post("/suggestions", json={
            "user_query": "Tell me about MACS program",
            "bot_response": "MACS is a Master of Applied Computer Science program at Dalhousie."
        })

    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert "suggestions" in data
    assert isinstance(data["suggestions"], list)

    # Check number of suggestions using constant
    assert len(data["suggestions"]) == EXPECTED_NUM_QUESTIONS
    for q in data["suggestions"]:
        assert "?" in q