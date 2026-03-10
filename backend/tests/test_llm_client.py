import pytest
from agent.llm_client import generate_answer


def test_generate_answer_requires_host(monkeypatch):
    monkeypatch.delenv("OLLAMA_HOST", raising=False)

    with pytest.raises(RuntimeError):
        generate_answer("hello")