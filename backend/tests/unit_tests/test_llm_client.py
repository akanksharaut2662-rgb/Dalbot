import sys
import os
import pytest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from llm.client import generate_answer

@pytest.mark.unit
def test_generate_answer_requires_host(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)

    with pytest.raises(RuntimeError):
        generate_answer("hello")

@pytest.mark.unit
def test_generate_answer_returns_text(monkeypatch):
    class FakeResponse:
        def raise_for_status(self): 
            pass        
        def json(self):
            data =  {"response": "Hello student"}
            return data

    def fake_post(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setenv("OLLAMA_HOST", "http://fake")

    import requests
    monkeypatch.setattr(requests, "post", fake_post)

    result = generate_answer("hi")

    assert result == "Hello student"        