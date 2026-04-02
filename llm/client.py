import os

import requests


DEFAULT_TIMEOUT = 300

def generate_answer(prompt: str) -> str:
    host = os.getenv("OLLAMA_HOST")

    if not host:
        raise RuntimeError("OLLAMA_HOST not configured")

    url = f"{host}/api/generate"
    payload = {
        "model": os.getenv("OLLAMA_MODEL", "phi3"),
        "prompt": prompt,
        "stream": False,
    }
    response = requests.post(
        url, 
        json=payload, 
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    return data.get("response", "")
