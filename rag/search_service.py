"""Semantic query engine used by the chat layer."""

import json
import logging
import os
from typing import Dict, List, Optional

from database.connection import get_connection
from rag.embeddings_service import embeddings_available, get_embedding

VECTOR_SEARCH_FLAG = "ENABLE_VECTOR_SEARCH"
VECTOR_SEARCH_ON = "true"
MIN_CHUNK_TEXT_LENGTH = 50
MIN_EMBEDDING_JSON_LENGTH = 10
DEFAULT_TOP_K = 5
PROGRAM_QUERY_BOOST = 0.15
MAX_SCORE = 1.0
SCORE_PRECISION = 4

SOURCE_PAGE = "page"
SOURCE_FILE = "file"

PROGRAM_QUERY_TERMS = (
    "program",
    "degree",
    "course",
    "offer",
    "study",
)
CATEGORY_RULES = (
    ("Admissions", ("admission", "apply")),
    ("Programs", ("program", "academic")),
    ("Fees", ("fee", "tuition", "finance")),
    ("Housing", ("housing", "residence")),
    (
        "Scholarships",
        ("scholarship", "bursary", "award"),
    ),
    ("Graduate Studies", ("graduate",)),
    ("Campus", ("campus", "map")),
)

logger = logging.getLogger(__name__)

PAGE_SOURCES_QUERY = """
    SELECT
        p.page_id as id,
        u.url,
        p.title,
        'page' as typ
    FROM pages p
    JOIN urls u ON p.url_id = u.url_id
"""

FILE_SOURCES_QUERY = """
    SELECT
        f.file_id as id,
        u.url,
        f.file_name as title,
        'file' as typ
    FROM files f
    JOIN urls u ON f.url_id = u.url_id
"""

VECTOR_ROWS_QUERY = """
    SELECT
        cc.chunk_id,
        cc.source_type,
        cc.source_id,
        cc.chunk_text,
        cc.embedding_json
    FROM content_chunks cc
    WHERE cc.chunk_text IS NOT NULL AND LENGTH(cc.chunk_text) > %s
      AND cc.embedding_json IS NOT NULL AND LENGTH(cc.embedding_json) > %s
"""

KEYWORD_ROWS_QUERY = """
    SELECT cc.chunk_id, cc.source_type, cc.source_id, cc.chunk_text
    FROM content_chunks cc
    WHERE cc.chunk_text IS NOT NULL AND LENGTH(cc.chunk_text) > %s
"""

def keyword_score(query: str, text: str) -> float:
    """Public wrapper for keyword scoring (for testing)."""
    return _keyword_score(query, text)

def cosine_similarity(a, b):
    return _cosine_similarity(a, b)


def infer_category(url: str):
    return _infer_category(url)

def vector_search(query, top_k, category_filter, sources):
    return _vector_search(query, top_k, category_filter, sources)

def _keyword_score(query: str, text: str) -> float:
    """Simple keyword overlap score (0-1)."""
    q_words = set(w.lower() for w in query.split() if len(w) > 2)
    t_words = set(w.lower() for w in text.split())
    if not q_words:
        return 0.0
    overlap = len(q_words & t_words) / len(q_words)
    query_lower = query.lower()
    text_lower = text.lower()
    if query_lower in text_lower:
        overlap = min(1.0, overlap + 0.5)
    return overlap


def get_sources_with_urls() -> Dict:
    """Build mapping: (source_type, source_id) -> metadata."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    result = {}

    try:
        _populate_sources(
            cursor,
            result,
            PAGE_SOURCES_QUERY,
            SOURCE_PAGE,
            "Dalhousie Page",
        )
        _populate_sources(
            cursor,
            result,
            FILE_SOURCES_QUERY,
            SOURCE_FILE,
            "Document",
        )
    finally:
        cursor.close()
        conn.close()

    return result


def _populate_sources(
    cursor,
    result: Dict,
    query: str,
    source_type: str,
    default_title: str,
) -> None:
    cursor.execute(query)
    for row in cursor.fetchall():
        source_key = (source_type, row["id"])
        result[source_key] = {
            "url": row["url"],
            "title": row["title"] or default_title,
            "category": _infer_category(row["url"]),
        }


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    """Cosine similarity between two vectors."""
    import math

    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _vector_search(
    query: str,
    top_k: int,
    category_filter: Optional[str],
    sources: Dict,
) -> List[Dict]:
    """Vector similarity search when embeddings exist in DB."""
    query_embedding = _build_query_embedding(query)
    if not query_embedding:
        return []

    rows = _fetch_vector_rows()
    if not rows:
        return []

    candidates = _build_vector_candidates(
        rows=rows,
        query_embedding=query_embedding,
        category_filter=category_filter,
        sources=sources,
    )

    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates[:top_k]


def _build_query_embedding(query: str) -> Optional[List[float]]:
    if not embeddings_available():
        return None
    return get_embedding(query)


def _vector_search_enabled() -> bool:
    return os.getenv(VECTOR_SEARCH_FLAG, "false").strip().lower() == VECTOR_SEARCH_ON


def _fetch_vector_rows() -> List[Dict]:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            VECTOR_ROWS_QUERY,
            (MIN_CHUNK_TEXT_LENGTH, MIN_EMBEDDING_JSON_LENGTH),
        )
        return cursor.fetchall()
    except Exception as exc:
        logger.debug("Vector row fetch failed: %s", exc)
        return []
    finally:
        cursor.close()
        conn.close()


def _build_vector_candidates(
    rows: List[Dict],
    query_embedding: List[float],
    category_filter: Optional[str],
    sources: Dict,
) -> List[Dict]:
    candidates = []
    for row in rows:
        candidate = _vector_candidate_from_row(
            row=row,
            query_embedding=query_embedding,
            category_filter=category_filter,
            sources=sources,
        )
        if candidate:
            candidates.append(candidate)
    return candidates


def _vector_candidate_from_row(
    row: Dict,
    query_embedding: List[float],
    category_filter: Optional[str],
    sources: Dict,
) -> Optional[Dict]:
    source_key = (
        row["source_type"],
        row["source_id"],
    )
    meta = sources.get(source_key)
    if not meta:
        return None
    if _filter_excludes(meta, category_filter):
        return None

    embedding = _parse_embedding(row.get("embedding_json"))
    if not embedding or len(embedding) != len(query_embedding):
        return None

    score = _cosine_similarity(query_embedding, embedding)
    return {
        "chunk_text": row["chunk_text"],
        "url": meta["url"],
        "title": meta["title"],
        "category": meta["category"],
        "source_type": row["source_type"],
        "score": round(score, SCORE_PRECISION),
    }


def _parse_embedding(raw_embedding: Optional[str]) -> Optional[List[float]]:
    try:
        parsed = json.loads(raw_embedding)
    except (json.JSONDecodeError, TypeError) as exc:
        logger.debug("Embedding JSON parse failed: %s", exc)
        return None
    return parsed if isinstance(parsed, list) else None


def _infer_category(url: str) -> str:
    """Infer category from URL path."""
    url_lower = url.lower()
    for category, terms in CATEGORY_RULES:
        if any(term in url_lower for term in terms):
            return category
    return "General"


def search(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    category_filter: Optional[str] = None,
) -> List[Dict]:
    """Search content chunks by query, using vector search when available."""
    sources = get_sources_with_urls()
    vector_results = _safe_vector_search(query, top_k, category_filter, sources)
    if vector_results:
        return vector_results

    rows = _fetch_keyword_rows()
    if not rows:
        return []

    candidates = _build_keyword_candidates(rows, sources, category_filter)
    scored = _score_candidates(query, candidates)
    return _rank_keyword_results(query, scored, top_k)


def _safe_vector_search(
    query: str,
    top_k: int,
    category_filter: Optional[str],
    sources: Dict,
) -> List[Dict]:
    try:
        return _vector_search(query, top_k, category_filter, sources)
    except Exception as exc:
        logger.debug("Vector search failed, falling back to keyword search: %s", exc)
        return []


def _fetch_keyword_rows() -> List[Dict]:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(KEYWORD_ROWS_QUERY, (MIN_CHUNK_TEXT_LENGTH,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def _build_keyword_candidates(
    rows: List[Dict],
    sources: Dict,
    category_filter: Optional[str],
) -> List[Dict]:
    candidates = []
    for row in rows:
        source_key = (
            row["source_type"],
            row["source_id"],
        )
        meta = sources.get(source_key)
        if not meta or _filter_excludes(meta, category_filter):
            continue
        candidates.append(
            {
                "chunk_text": row["chunk_text"],
                "url": meta["url"],
                "title": meta["title"],
                "category": meta["category"],
                "source_type": row["source_type"],
            }
        )
    return candidates


def _filter_excludes(meta: Dict, category_filter: Optional[str]) -> bool:
    if not category_filter:
        return False
    return meta["category"].lower() != category_filter.lower()


def _score_candidates(query: str, candidates: List[Dict]) -> List:
    scored = [(_keyword_score(query, candidate["chunk_text"]), candidate) for candidate in candidates]
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored


def _rank_keyword_results(query: str, scored: List, top_k: int) -> List[Dict]:
    top_scored = scored[:top_k]
    is_program_query = _is_program_query(query)
    results = []
    for score, candidate in top_scored:
        if score <= 0:
            continue
        final_score = _boost_program_pages(score, candidate, is_program_query)
        results.append(
            {
                "chunk_text": candidate["chunk_text"],
                "url": candidate["url"],
                "title": candidate["title"],
                "category": candidate["category"],
                "source_type": candidate.get(
                    "source_type",
                    SOURCE_FILE,
                ),
                "score": round(final_score, SCORE_PRECISION),
            }
        )
    results.sort(key=lambda item: item["score"], reverse=True)
    return results[:top_k]


def _is_program_query(query: str) -> bool:
    query_lower = query.lower()
    return any(term in query_lower for term in PROGRAM_QUERY_TERMS)


def _boost_program_pages(score: float, candidate: Dict, is_program_query: bool) -> float:
    if is_program_query and candidate.get("source_type") == SOURCE_PAGE:
        return min(MAX_SCORE, score + PROGRAM_QUERY_BOOST)
    return score
