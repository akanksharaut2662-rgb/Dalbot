from typing import List, Dict, Optional
from agent.semantic_search import search
from agent.llm import llm_available, generate_answer


def _format_sources(sources: List[Dict]) -> str:
    seen = set()
    lines = []
    for s in sources:
        key = (s["url"], s["title"])
        if key in seen:
            continue
        seen.add(key)
        lines.append(f"• {s['title']} ({s['category']}): {s['url']}")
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
        # Skip empty lines at start, very short lines (nav links), or lines that are just a title repeat
        if not line:
            continue
        if len(line) < 40 and not line.endswith("."):
            continue  # likely a breadcrumb or nav item
        cleaned.append(line)
    return "\n".join(cleaned).strip()

def _extract_answer_from_top_chunk(results: List[Dict], max_chars: int = 600) -> str:
    page_results = [r for r in results if r.get("source_type") == "page"]
    ordered = page_results if page_results else results

    if not ordered:
        return ""

    top = _clean_chunk_text(ordered[0]["chunk_text"])  # <-- clean here

    if len(top) <= max_chars:
        return top

    excerpt = top[:max_chars]
    last_period = excerpt.rfind(".")
    if last_period > max_chars // 2:
        excerpt = excerpt[: last_period + 1]
    elif "\n\n" in excerpt:
        excerpt = excerpt[: excerpt.rfind("\n\n") + 1].rstrip()
    return excerpt


def get_reply(
    query: str,
    session_id: Optional[str] = None,
    conversation_history: Optional[List[Dict]] = None,
    category_filter: Optional[str] = None,
    top_k: int = 5
) -> Dict:
 
    history = conversation_history or []
    results = search(query, top_k=top_k, category_filter=category_filter)

    if not results:
        return {
            "text": "I couldn't find relevant information in the Dalhousie database. "
                    "Try rephrasing your question, or use the Refresh button to update content.",
            "sources": []
        }

    seen_urls = set()
    sources = []
    for r in results:
        url = r["url"]
        if url not in seen_urls:
            seen_urls.add(url)
            sources.append({"url": url, "title": r["title"], "category": r["category"]})

    # RAG: use Groq to generate answer from retrieved context when GROQ_API_KEY is set
    if llm_available():
        context = _build_context(results, max_chars=3500)
        answer_text = generate_answer(
            context=context,
            query=query,
            conversation_history=history,
        )
        if answer_text:
            text = (
                "Here's what I found from Dalhousie University:\n\n"
                + answer_text
            )
            return {"text": text, "sources": sources}

    # Fallback: return top chunk (no Groq key or generation failed)
    answer_text = _extract_answer_from_top_chunk(results, max_chars=550)
    text = (
        "Here's what I found from Dalhousie University:\n\n"
        + answer_text
    )

    return {"text": text, "sources": sources}
