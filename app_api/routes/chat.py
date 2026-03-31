"""
Chat API - Sprint 1
POST /chat - Natural language Q&A with source links and session memory.
"""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from agent.chat_engine import get_reply

router = APIRouter(prefix="/chat", tags=["chat"])

#Load DalOnline Navigation Map

NAV_PATH = Path("backend/knowledge/dal_navigation.json")

try:
    with open(NAV_PATH, "r", encoding="utf-8") as f:
        DAL_NAVIGATION = json.load(f)
except FileNotFoundError:
    DAL_NAVIGATION = {}
    print("⚠ DalOnline navigation file not found.")


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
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

def match_navigation(query: str):
    query_lower = query.lower()

    for key, value in DAL_NAVIGATION.items():
        for keyword in value["keywords"]:
            if keyword in query_lower:
                return value["path"]

    return None

@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Send a message and get AI response with source links.
    Supports session history for follow-up questions.
    """
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    query = request.message.strip()

    # Only use navigation shortcut for standalone first-turn queries.
    nav_path = None
    if not request.history:
        nav_path = match_navigation(query)

    if nav_path:
    # Build context from navigation steps and send to LLM
        nav_context = "DalOnline Navigation Steps:\n" + "\n".join(
            f"{i+1}. {step}" for i, step in enumerate(nav_path)
        )
        from agent.prompt_builder import build_prompt
        from agent.llm_client import generate_answer
        prompt = build_prompt(query, [nav_context])
        try:
            answer = generate_answer(prompt)
        except Exception:
            # Fallback to plain steps if LLM fails
            answer = "Here's how to find it on DalOnline:\n" + "\n".join(
                f"{i+1}. {step}" for i, step in enumerate(nav_path)
            )
        return ChatResponse(text=answer, sources=[])

    history = []
    if request.history:
        history = [{"role": m.role, "text": m.text} for m in request.history]

    result = get_reply(
        query=request.message.strip(),
        context={
            "session_id": request.session_id,
            "conversation_history": history
        },
        category_filter=request.category,
        follow_up={
            "selections": request.follow_up_selections,
            "other": request.follow_up_other
        }
    )

    return ChatResponse(
        text=result["text"],
        sources=result["sources"],
        follow_up_options=result.get("follow_up_options", []),
        needs_clarification=result.get("needs_clarification", False),
    )

