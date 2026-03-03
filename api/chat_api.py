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


def match_navigation(query: str):
    """
    Simple keyword-based matching for DalOnline navigation.
    """
    query_lower = query.lower()

    for item in DAL_NAVIGATION.values():
        for keyword in item.get("keywords", []):
            if keyword.lower() in query_lower:
                return item.get("path", [])

    return None

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    text: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    history: Optional[List[ChatMessage]] = None
    category: Optional[str] = None


class ChatResponse(BaseModel):
    text: str
    sources: List[dict]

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

    # Try DalOnline Navigation
    nav_path = match_navigation

    if nav_path:
        formatted_path = " > ".join(nav_path)
        return ChatResponse(
            text=formatted_path,
            sources=[]
        )

    history = []
    if request.history:
        history = [{"role": m.role, "text": m.text} for m in request.history]

    result = get_reply(
        query=request.message.strip(),
        session_id=request.session_id,
        conversation_history=history,
        category_filter=request.category,
    )

    return ChatResponse(text=result["text"], sources=result["sources"])

