"""
Semantic AI Query Engine - Sprint 1 Story 2
Basic keyword search over Dalhousie content (pages and files).
"""

from typing import List, Dict, Optional
from database.connection import get_connection


def _keyword_score(query: str, text: str) -> float:
    """Simple keyword overlap score (0-1)."""
    q_words = set(w.lower() for w in query.split() if len(w) > 2)
    t_words = set(w.lower() for w in text.split())
    if not q_words:
        return 0.0
    overlap = len(q_words & t_words) / len(q_words)
    # Bonus for phrase matches
    query_lower = query.lower()
    text_lower = text.lower()
    if query_lower in text_lower:
        overlap = min(1.0, overlap + 0.5)
    return overlap


def get_sources_with_urls() -> Dict:
    """
    Build mapping: (source_type, source_id) -> {url, title, category}
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    result = {}

    try:
        cursor.execute("""
            SELECT p.page_id as id, u.url, p.title, 'page' as typ
            FROM pages p
            JOIN urls u ON p.url_id = u.url_id
        """)
        for row in cursor.fetchall():
            result[("page", row["id"])] = {
                "url": row["url"],
                "title": row["title"] or "Dalhousie Page",
                "category": _infer_category(row["url"])
            }

        cursor.execute("""
            SELECT f.file_id as id, u.url, f.file_name as title, 'file' as typ
            FROM files f
            JOIN urls u ON f.url_id = u.url_id
        """)
        for row in cursor.fetchall():
            result[("file", row["id"])] = {
                "url": row["url"],
                "title": row["title"] or "Document",
                "category": _infer_category(row["url"])
            }
    finally:
        cursor.close()
        conn.close()

    return result


def _infer_category(url: str) -> str:
    """Infer category from URL path (Story 5 - Category-Based Filtering)."""
    url_lower = url.lower()
    if "admission" in url_lower or "apply" in url_lower:
        return "Admissions"
    if "program" in url_lower or "academic" in url_lower:
        return "Programs"
    if "fee" in url_lower or "tuition" in url_lower or "finance" in url_lower:
        return "Fees"
    if "housing" in url_lower or "residence" in url_lower:
        return "Housing"
    if "scholarship" in url_lower or "bursary" in url_lower or "award" in url_lower:
        return "Scholarships"
    if "graduate" in url_lower:
        return "Graduate Studies"
    if "campus" in url_lower or "map" in url_lower:
        return "Campus"
    return "General"


def search(
    query: str,
    top_k: int = 5,
    category_filter: Optional[str] = None
) -> List[Dict]:
    """
    Search content chunks by query. Uses semantic embeddings if available, else keyword scoring.

    Returns list of {chunk_text, url, title, category, score}.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    sources = get_sources_with_urls()

    try:
        cursor.execute("""
            SELECT cc.chunk_id, cc.source_type, cc.source_id, cc.chunk_text
            FROM content_chunks cc
            WHERE cc.chunk_text IS NOT NULL AND LENGTH(cc.chunk_text) > 50
        """)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    if not rows:
        return []

    # Build candidate list with source metadata
    candidates = []
    for r in rows:
        key = (r["source_type"], r["source_id"])
        if key not in sources:
            continue
        meta = sources[key]
        if category_filter and meta["category"].lower() != category_filter.lower():
            continue
        candidates.append({
            "chunk_text": r["chunk_text"],
            "url": meta["url"],
            "title": meta["title"],
            "category": meta["category"],
            "source_type": r["source_type"],
        })

    # Score and rank using keyword overlap
    scored = [(_keyword_score(query, c["chunk_text"]), c) for c in candidates]

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]

    # Boost page results for program/admission-style queries (web pages have better program info)
    q_lower = query.lower()
    is_program_query = any(w in q_lower for w in ["program", "degree", "course", "offer", "study"])
    results = []
    for s, c in top:
        if s <= 0:
            continue
        score = s
        if is_program_query and c.get("source_type") == "page":
            score = min(1.0, score + 0.15)
        results.append({
            "chunk_text": c["chunk_text"],
            "url": c["url"],
            "title": c["title"],
            "category": c["category"],
            "source_type": c.get("source_type", "file"),
            "score": round(score, 4)
        })
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]
