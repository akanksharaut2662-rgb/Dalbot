import os

import requests


def generate_answer(prompt: str) -> str:
    host = os.getenv("OLLAMA_HOST")

    if not host:
        raise RuntimeError("OLLAMA_HOST not configured")

    response = requests.post(
        f"{host}/api/generate",
        json={
            "model": os.getenv("OLLAMA_MODEL", "phi3"),
            "prompt": prompt,
            "stream": False,
        },
        timeout=300,
    )

    response.raise_for_status()

    return response.json().get("response", "")
