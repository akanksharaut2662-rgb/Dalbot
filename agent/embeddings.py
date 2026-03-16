"""
Embedding client for RAG. Uses local sentence-transformers (free, no API key).
"""

import os
from typing import List, Optional

LOCAL_MODEL = "all-MiniLM-L6-v2"

_local_model = None


def _get_local_model():
    """Lazy-load sentence-transformers model."""
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer
        _local_model = SentenceTransformer(LOCAL_MODEL)
    return _local_model


def get_embedding(text: str) -> Optional[List[float]]:
    """Return embedding vector for text using local sentence-transformers."""
    if not text or not text.strip():
        return None
    text_clean = text.replace("\n", " ").strip()[:8000]
    try:
        model = _get_local_model()
        vec = model.encode(text_clean)
        return vec.tolist()
    except Exception:
        return None


def embeddings_available() -> bool:
    """True if sentence-transformers can be used."""
    try:
        from sentence_transformers import SentenceTransformer
        return True
    except ImportError:
        return False
