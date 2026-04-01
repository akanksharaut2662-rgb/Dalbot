"""Chat API - Q&A with source links."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from agent.chat_engine import get_reply

router = APIRouter(prefix="/chat", tags=["chat"])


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
