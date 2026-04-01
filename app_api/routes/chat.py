"""Chat API - Q&A with source links."""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from agent.chat_engine import get_reply

router = APIRouter(prefix="/chat", tags=["chat"])

NAV_PATH = Path("backend/knowledge/dal_navigation.json")

try:
    with open(NAV_PATH, "r", encoding="utf-8") as f:
        DAL_NAVIGATION = json.load(f)
except FileNotFoundError:
    DAL_NAVIGATION = {}


class ChatMessage(BaseModel):
    role: str
    text: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    history: Optional[List[ChatMessage]] = None
    category: Optional[str] = None
    follow_up_selections: Optional[List[str]] = None
    follow_up_other: Optional[str] = None


class ChatResponse(BaseModel):
    text: str
    sources: List[dict]
    follow_up_options: Optional[List[str]] = None
    needs_clarification: bool = False


def match_navigation(query):
    """Return nav path if query matches a keyword."""
    lower = query.lower()
    for _key, val in DAL_NAVIGATION.items():
        for kw in val["keywords"]:
            if kw in lower:
                return val["path"]
    return None


def _format_nav_steps(nav_path):
    """Build numbered navigation steps string."""
    lines = [
        f"{i+1}. {step}"
        for i, step in enumerate(nav_path)
    ]
    return "\n".join(lines)


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest):
    """AI response with source links."""
    msg = request.message
    if not msg or not msg.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty",
        )

    query = msg.strip()

    nav_path = None
    if not request.history:
        nav_path = match_navigation(query)

    if nav_path:
        steps = _format_nav_steps(nav_path)
        nav_context = "DalOnline Navigation Steps:\n" + steps
        from agent.prompt_builder import build_prompt
        from agent.llm_client import generate_answer
        prompt = build_prompt(query, [nav_context])
        try:
            answer = generate_answer(prompt)
        except Exception:
            fallback = "Here's how to find it on DalOnline:\n"
            answer = fallback + steps
        return ChatResponse(text=answer, sources=[])

    history = []
    if request.history:
        history = [
            {"role": m.role, "text": m.text}
            for m in request.history
        ]

    result = get_reply(
        query=request.message.strip(),
        context={
            "session_id": request.session_id,
            "conversation_history": history,
        },
        category_filter=request.category,
        follow_up={
            "selections": request.follow_up_selections,
            "other": request.follow_up_other,
        },
    )

    fup = result.get("follow_up_options", [])
    clarify = result.get("needs_clarification", False)
    return ChatResponse(
        text=result["text"],
        sources=result["sources"],
        follow_up_options=fup,
        needs_clarification=clarify,
    )
