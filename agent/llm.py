"""
LLM client for RAG answer generation. Uses Groq only; set GROQ_API_KEY in .env.
Calls Groq via the openai Python package (Groq exposes a compatible endpoint).
"""

import os
from typing import List, Dict, Optional

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")

SYSTEM_PROMPT = """You are a helpful Dalhousie University assistant. Answer the user's question using ONLY the provided context from Dalhousie's official pages and documents. If the context does not contain enough information, say so and suggest rephrasing or checking the linked sources. Keep answers concise and accurate. Do not invent information."""


def llm_available() -> bool:
    """True if GROQ_API_KEY is set."""
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def _build_messages(
    context: str,
    query: str,
    conversation_history: Optional[List[Dict]] = None,
    max_history_turns: int = 2,
) -> List[Dict]:
    """Build messages for chat API: system, optional history, and current user message with context."""
    user_content = f"""Context from Dalhousie University sources:

{context}

---
User question: {query}"""

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if conversation_history:
        recent = conversation_history[-(max_history_turns * 2) :]
        for msg in recent:
            role = msg.get("role", "user")
            text = msg.get("text", "")
            if role in ("user", "assistant") and text:
                messages.append({"role": role, "content": text})

    messages.append({"role": "user", "content": user_content})
    return messages


def generate_answer(
    context: str,
    query: str,
    conversation_history: Optional[List[Dict]] = None,
) -> Optional[str]:
    """
    Generate an answer from the given context and query using Groq.
    Returns None if GROQ_API_KEY is not set or generation fails.
    """
    if not context or not query or not context.strip():
        return None

    if not llm_available():
        return None

    messages = _build_messages(context, query, conversation_history)

    try:
        from openai import OpenAI
        client = OpenAI(
            base_url=GROQ_BASE_URL,
            api_key=os.getenv("GROQ_API_KEY"),
        )
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            max_tokens=800,
            temperature=0.3,
        )
        if resp.choices and resp.choices[0].message.content:
            return resp.choices[0].message.content.strip()
    except Exception:
        pass
    return None
