from pathlib import Path
from typing import List, Dict, Optional
import logging
import json
import re
from rag.search_service import search
from llm.client import generate_answer
from llm.prompt_builder import build_prompt

logger = logging.getLogger(__name__)


BROAD_QUERY_KEYWORDS = {
    "about", 
    "info", 
    "information", 
    "tell", 
    "explain", 
    "overview", 
    "details"
}

# DalOnline Navigation Data
NAV_PATH = Path("backend/knowledge/dal_navigation.json")
try:
    with open(NAV_PATH, "r", encoding="utf-8") as f:
        DAL_NAVIGATION = json.load(f)
except Exception as e:
    if NAV_PATH.exists():
        logger.error(f"Failed to load navigation file at {NAV_PATH}: {e}")
    DAL_NAVIGATION = {}

CLARIFICATION_STOPWORDS = {
    "tell", "me", "something", "about", "at", "for", "the", "a", "an", "in",
    "on", "of", "to", "and", "dalhousie", "university", "please", "regarding",
    "info", "information", "details", "more", "anything",
}

CAMPUS_LIFE_KEYWORDS = {
    "campus", 
    "life", 
    "student", 
    "students", 
    "club", 
    "clubs", 
    "society",
    "societies", 
    "residence", 
    "residences", 
    "housing", 
    "accommodation",
    "event", 
    "events", 
    "community", 
    "wellness", 
    "support", 
    "services",
    "recreation", 
    "athletics", 
    "gym", 
    "library", 
    "safety", 
    "food", 
    "dining",
}

# ----------------------------
# Constants (avoid magic numbers)
# ----------------------------

MAX_CONTEXT_CHARS = 3000
MIN_LINE_LENGTH = 40
MAX_EXCERPT_CHARS = 600
FALLBACK_EXCERPT_CHARS = 550

MAX_FOLLOW_UP_OPTIONS = 4
MAX_QUERY_KEYWORDS = 3
MAX_QUERY_TOKENS = 9
TOP_K_RESULTS = 5

MIN_TOPIC_TOKEN_LENGTH = 3
HALF_RATIO_DIVISOR = 2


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

def format_sources(sources: List[Dict]) -> str:
    """Public wrapper for source formatting."""
    return _format_sources(sources)


def _match_dalonline_navigation(query: str) -> Optional[List[str]]:
    """Return navigation steps if query matches DalOnline keywords."""
    lower_query = query.lower()
    # Check if the query is specifically about DalOnline or its variants
    is_dalonline = "dalonline" in lower_query or "dal online" in lower_query
    
    if is_dalonline:
        for _key, val in DAL_NAVIGATION.items():
            for kw in val.get("keywords", []):
                # Ensure it's a word match or controlled substring to avoid false positives
                if kw.lower() in lower_query:
                    return val.get("path")
    return None


def _build_context(results: List[Dict], max_chars: int = MAX_CONTEXT_CHARS) -> str:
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

def build_context(results: List[Dict], max_chars: int = MAX_CONTEXT_CHARS) -> str:
    """Public wrapper for context building."""
    return _build_context(results, max_chars)

def _clean_chunk_text(text: str) -> str:
    """Remove short navigation/breadcrumb lines from scraped page content."""
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if len(line) < MIN_LINE_LENGTH and not line.endswith("."):
            continue
        cleaned.append(line)
    return "\n".join(cleaned).strip()

def clean_chunk_text(text: str) -> str:
    """Public wrapper for chunk cleaning."""
    return _clean_chunk_text(text)

def _extract_answer_from_top_chunk(results: List[Dict], max_chars: int = MAX_EXCERPT_CHARS) -> str:
    page_results = [r for r in results if r.get("source_type") == "page"]
    ordered = page_results if page_results else results

    if not ordered:
        return ""

    top = _clean_chunk_text(ordered[0]["chunk_text"])

    if len(top) <= max_chars:
        return top

    excerpt = top[:max_chars]
    last_period = excerpt.rfind(".")
    if last_period > max_chars // HALF_RATIO_DIVISOR:
        excerpt = excerpt[: last_period + 1]
    elif "\n\n" in excerpt:
        excerpt = excerpt[: excerpt.rfind("\n\n") + 1].rstrip()
    return excerpt

def extract_answer_from_top_chunk(results: List[Dict], max_chars: int = MAX_EXCERPT_CHARS) -> str:
    """Public wrapper for top-chunk answer extraction."""
    return _extract_answer_from_top_chunk(results, max_chars)


def _build_follow_up_options(results: List[Dict], max_options: int = MAX_FOLLOW_UP_OPTIONS) -> List[str]:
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


def _build_query_followups(query: str, max_options: int = MAX_QUERY_KEYWORDS) -> List[str]:
    words = [w.strip(".,!?;:()[]{}\"'").lower() for w in query.split()]
    keywords = []
    seen = set()

    for w in words:
        if len(w) < MAX_FOLLOW_UP_OPTIONS:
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


def _is_broad_query(query: str, conversation_history: Optional[List[Dict]], follow_up_selections: Optional[List[str]]) -> bool:
    if follow_up_selections:
        return False

    # Clean and lowercase tokens, filtering out empty strings
    tokens = [
        t.strip(".,!?;:()[]{}\"'").lower() 
        for t in query.split() if t.strip()
    ]
    if len(tokens) >= MAX_QUERY_TOKENS:
        return False

    has_generic_cue = any(t in BROAD_QUERY_KEYWORDS for t in tokens)
    return has_generic_cue

def _extract_topic_tokens(words: List[str]) -> List[str]:
    tokens = []
    for w in words:
        if len(w) < MIN_TOPIC_TOKEN_LENGTH:
            continue
        if w in BROAD_QUERY_KEYWORDS or w in CLARIFICATION_STOPWORDS:
            continue
        tokens.append(w)
    return tokens[:MAX_QUERY_KEYWORDS]

def _build_clarification_questions(query: str, max_options: int = MAX_FOLLOW_UP_OPTIONS) -> List[str]:
    words = re.findall(r"[a-zA-Z0-9']+", query.lower())

    topic_tokens = _extract_topic_tokens(words)
    topic = " ".join(topic_tokens) if topic_tokens else "this topic"

    token_set = set(topic_tokens)
    is_campus_life = bool(token_set & CAMPUS_LIFE_KEYWORDS) or "campus life" in query.lower()

    if is_campus_life:
        options = [
            f"Do you want information about housing and residence options for {topic}?",
            f"Are you asking about clubs, societies, and student activities for {topic}?",
            (
                f"Should I focus on campus facilities, "
                f"recreation, and daily student services for {topic}?"
            ),    
            (
                f"Are you interested in student support, "
                f"wellness, and campus safety for {topic}?"
            ),
        ]
    else:
        options = [
            f"Are you looking for admission requirements for {topic}?",
            f"Do you want tuition and funding details for {topic}?",
            f"Should I focus on course structure and duration for {topic}?",
            f"Are you interested in career outcomes after {topic}?",
        ]
    return options[:max_options]

def _is_valid_question(item, seen):
    if not isinstance(item, str):
        return None

    q = item.strip()
    if not q:
        return None

    if not q.endswith("?"):
        q += "?"

    if q in seen:
        return None

    return q

def _extract_json_array_string(raw: str) -> str:
    if not raw or not raw.strip():
        return ""
    text = raw.strip()
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    return text

def _load_json_list(text: str) -> List:
    if not text:
        return []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return parsed
    except Exception as e:
        logger.error(f"Failed to parse LLM response as JSON: {e}. Raw: {text[:100]}")
    return []

def _parse_llm_question_list(raw: str, max_options: int = MAX_FOLLOW_UP_OPTIONS) -> List[str]:
    json_str = _extract_json_array_string(raw)
    parsed = _load_json_list(json_str)

    options: List[str] = []
    seen = set()
    for item in parsed:
        q = _is_valid_question(item, seen)
        if not q:
            continue
        seen.add(q)
        options.append(q)
        if len(options) >= max_options:
            break
    return options


def _build_llm_clarifications(query: str, max_options: int = MAX_FOLLOW_UP_OPTIONS) -> List[str]:
    prompt = (
        "Generate concise and query-relevant clarification questions for a broad student query "
        "about Dalhousie University. "
        "Keep the questions in the same topical domain as the user's query " 
        "(for example, campus life should stay about housing, clubs, facilities, wellness, services, or safety). "
        "Do not switch to unrelated domains like admissions or tuition unless the query is about them. "
        "Return ONLY a JSON array of strings. Each item must be a question ending with '?'. "
        f"Limit to {max_options} items. Query: {query}"
    )
    try:
        raw = generate_answer(prompt)
        llm_options = _parse_llm_question_list(raw, max_options=max_options)
        if llm_options:
            return llm_options
    except Exception as e:
        logger.error(f"LLM clarification generation failed: {e}")
        # LLM failed, fallback to rule-based questions
        return _build_clarification_questions(query, max_options=max_options)

def _refine_query(query, follow_up_selections, follow_up_other):
    refined_parts = []

    if follow_up_selections:
        refined_parts.extend([
            s.strip() for s in follow_up_selections
            if isinstance(s, str) and s.strip()
        ])

    if isinstance(follow_up_other, str) and follow_up_other.strip():
        refined_parts.append(follow_up_other.strip())

    if refined_parts:
        return query + " | " + " | ".join(refined_parts)

    return query

def _no_results_response(refined_query):
    msg = (
        "I couldn't find relevant information in the Dalhousie database. "
        "Try rephrasing your question, or use the Refresh button to update content."
    )
    return {
        "text": msg,
        "sources": [],
        "follow_up_options": _build_query_followups(refined_query),
        "needs_clarification": False,
    }

def _generate_answer_with_fallback(query, results):
    context = _build_context(results)
    try:
        prompt = build_prompt(query, [context])
        return generate_answer(prompt)
    except Exception as e:
        logger.error(f"Primary answer generation failed: {e}")
        return _extract_answer_from_top_chunk(
            results,
            max_chars=FALLBACK_EXCERPT_CHARS
        )    

def _handle_dalonline_query(query: str, nav_path: List[str]) -> Dict:
    steps_str = "\n".join(
        [f"{i+1}. {s}" for i, s in enumerate(nav_path)]
    )
    nav_context = (
        f"Navigation Path:\n{steps_str}\n\n"
        "STRICT_INSTRUCTION: Provide the above steps to the user exactly. "
        "Do not add generic outside information."
    )
    try:
        prompt = build_prompt(query, [nav_context])
        answer = generate_answer(prompt)
        # Add a specific prefix for clarity if not already there
        if not answer.startswith("To"):
            answer = f"To complete this on DalOnline, please follow these steps:\n\n{answer}"
        return {
            "text": answer,
            "sources": [{
                "title": "DalOnline Navigation Guide", 
                "url": "https://dalonline.dal.ca/", 
                "category": "Navigation"
            }],
            "follow_up_options": [],
            "needs_clarification": False,
        }
    except Exception as e:
        logger.error(f"DalOnline navigation LLM failed: {e}")
        # Fallback if LLM fails
        return {
            "text": f"To complete this on DalOnline, please follow these steps:\n\n{steps_str}",
            "sources": [],
            "follow_up_options": [],
            "needs_clarification": False,
        }

def _process_search_results(query: str, results: List[Dict]) -> Dict:
    # Build Source list
    seen_urls = set()
    sources = []
    for r in results:
        url = r["url"]
        if url not in seen_urls:
            seen_urls.add(url)
            sources.append({
                "url": url, 
                "title": r["title"], 
                "category": r["category"]
            })

    #Generate answer 
    answer_text = _generate_answer_with_fallback(query, results)

    text = f"Here's what I found from Dalhousie University:\n\n{answer_text}"

    return {
        "text": text,
        "sources": sources,
        "follow_up_options": _build_follow_up_options(results),
        "needs_clarification": False,
    }

def get_reply(
    query: str,
    context: Optional[Dict] = None,
    category_filter: Optional[str] = None,
    follow_up: Optional[Dict] = None,
    top_k: int = TOP_K_RESULTS
) -> Dict:

    # Extract grouped parameters
    context = context or {}
    session_id = context.get("session_id")
    conversation_history = context.get("conversation_history")

    follow_up = follow_up or {}
    follow_up_selections = follow_up.get("selections")
    follow_up_other = follow_up.get("other")


    refined_query = _refine_query(query, follow_up_selections, follow_up_other)

    # Priority 1: Check for specialized DalOnline navigation steps
    nav_path = _match_dalonline_navigation(query)
    if nav_path:
        return _handle_dalonline_query(query, nav_path)

    try:
        results = search(refined_query, top_k=top_k, category_filter=category_filter)
    except Exception as e:
        logger.error(f"Search service failed: {e}")
        results = []

    if _is_broad_query(query, conversation_history, follow_up_selections):
        return {
            "text": "I can help with that. Could you narrow this down so I can give a precise answer?",
            "sources": [],
            "follow_up_options": _build_llm_clarifications(query),
            "needs_clarification": True,
        }

    if not results:
        return _no_results_response(refined_query)

    return _process_search_results(query, results)
