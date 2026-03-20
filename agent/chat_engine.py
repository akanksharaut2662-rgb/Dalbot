from typing import List, Dict, Optional
from agent.semantic_search import search
from agent.llm_client import generate_answer
from agent.prompt_builder import build_prompt


def _format_sources(sources: List[Dict]) -> str:
    seen = set()
    lines = []
    for s in sources:
        key = (s["url"], s["title"])
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"- {s['title']} ({s['category']}): {s['url']}")
    return "\n".join(lines) if lines else "No sources available."


def _build_context(results: List[Dict], max_chars: int = 3000) -> str:
    """Build context string from search results."""
    parts = []
    total = 0
    for r in results:
        text = r["chunk_text"].strip()
        if total + len(text) > max_chars:
            break
        parts.append(text)
        total += len(text)
    return "\n\n---\n\n".join(parts)

def _clean_chunk_text(text: str) -> str:
    """Remove short navigation/breadcrumb lines from scraped page content."""
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if len(line) < 40 and not line.endswith("."):
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()

def _extract_answer_from_top_chunk(results: List[Dict], max_chars: int = 600) -> str:
    page_results = [r for r in results if r.get("source_type") == "page"]
    ordered = page_results if page_results else results

    if not ordered:
        return ""

    top = _clean_chunk_text(ordered[0]["chunk_text"])

    if len(top) <= max_chars:
        return top

    excerpt = top[:max_chars]
    last_period = excerpt.rfind(".")
    if last_period > max_chars // 2:
        excerpt = excerpt[: last_period + 1]
    elif "\n\n" in excerpt:
        excerpt = excerpt[: excerpt.rfind("\n\n") + 1].rstrip()
    return excerpt


def _build_follow_up_options(results: List[Dict], max_options: int = 4) -> List[str]:
    options: List[str] = []
    seen = set()

    for r in results:
        title = (r.get("title") or "").strip()
        if not title or title in seen:
            continue
        seen.add(title)
        options.append(title)
        if len(options) >= max_options:
            break

    return options


def _build_query_aware_follow_up_options(query: str, max_options: int = 3) -> List[str]:
    words = [w.strip(".,!?;:()[]{}\"'").lower() for w in query.split()]
    keywords = []
    seen = set()

    for w in words:
        if len(w) < 4:
            continue
        if w in seen:
            continue
        seen.add(w)
        keywords.append(w)
        if len(keywords) >= max_options:
            break

    if not keywords:
        return ["Could you share a bit more detail about your question?"]

    return [f"More about {k}" for k in keywords]


def get_reply(
    query: str,
    session_id: Optional[str] = None,
    conversation_history: Optional[List[Dict]] = None,
    category_filter: Optional[str] = None,
    follow_up_selections: Optional[List[str]] = None,
    follow_up_other: Optional[str] = None,
    top_k: int = 5
) -> Dict:
    refined_parts = []
    if follow_up_selections:
        refined_parts.extend([s.strip() for s in follow_up_selections if isinstance(s, str) and s.strip()])
    if isinstance(follow_up_other, str) and follow_up_other.strip():
        refined_parts.append(follow_up_other.strip())

    refined_query = query
    if refined_parts:
        refined_query = query + " | " + " | ".join(refined_parts)

    try:
        results = search(refined_query, top_k=top_k, category_filter=category_filter)
    except Exception:
        results = []

    if not results:
        return {
            "text": "I couldn't find relevant information in the Dalhousie database. "
                    "Try rephrasing your question, or use the Refresh button to update content.",
            "sources": [],
            "follow_up_options": _build_query_aware_follow_up_options(refined_query),
        }

    # Build Source list
    seen_urls = set()
    sources = []
    for r in results:
        url = r["url"]
        if url not in seen_urls:
            seen_urls.add(url)
            sources.append({"url": url, "title": r["title"], "category": r["category"]})


    # LLM Generation (With FallBack)context = _build_context(results)

    context = _build_context(results)
    try:
        prompt = build_prompt(query, [context])
        answer_text = generate_answer(prompt)

    except Exception:
        # fallback if LLM not available
        answer_text = _extract_answer_from_top_chunk(results, max_chars=550)
    text = (
        "Here's what I found from Dalhousie University:\n\n"
        + answer_text
    )

    return {
        "text": text,
        "sources": sources,
        "follow_up_options": _build_follow_up_options(results),
    }
