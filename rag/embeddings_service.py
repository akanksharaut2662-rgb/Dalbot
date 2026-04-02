"""Embedding client for RAG. Uses local sentence-transformers."""

import logging
from typing import List, Optional

LOCAL_MODEL = "all-MiniLM-L6-v2"
MAX_EMBEDDING_TEXT_CHARS = 8000

_local_model = None
logger = logging.getLogger(__name__)


def _get_local_model():
    """Lazy-load sentence-transformers model."""
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer

        _local_model = SentenceTransformer(LOCAL_MODEL)
    return _local_model

def get_local_model():
    """Public accessor for the local model (used in tests)."""
    return _get_local_model()

def get_embedding(text: str) -> Optional[List[float]]:
    """Return embedding vector for text using local sentence-transformers."""
    if not text or not text.strip():
        return None
    text_clean = text.replace("\n", " ").strip()[:MAX_EMBEDDING_TEXT_CHARS]
    try:
        model = _get_local_model()
        vec = model.encode(text_clean)
        return vec.tolist()
    except Exception as exc:
        logger.debug("Embedding generation failed: %s", exc)
        return None


def embeddings_available() -> bool:
    """True if sentence-transformers can be used."""
    try:
        from sentence_transformers import SentenceTransformer as _SentenceTransformer

        _ = _SentenceTransformer
        return True
    except ImportError as exc:
        logger.debug("sentence-transformers unavailable: %s", exc)
        return False
