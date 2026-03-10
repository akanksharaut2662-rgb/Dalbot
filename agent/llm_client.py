import os
import requests


def generate_answer(prompt: str) -> str:
    host = os.getenv("OLLAMA_HOST")

    if not host:
        raise RuntimeError("OLLAMA_HOST not configured")

    response = requests.post(
        f"{host}/api/generate",
        json={
            "model": os.getenv("OLLAMA_MODEL", "llama3"),
            "prompt": prompt,
            "stream": False
        },
        timeout=60
    )

    response.raise_for_status()

    return response.json().get("response", "")