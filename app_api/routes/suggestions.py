"""Follow-up suggestion endpoint."""

from fastapi import APIRouter
from pydantic import BaseModel
from llm.client import generate_answer
import logging

router = APIRouter(
    prefix="/suggestions", tags=["suggestions"]
)

MAX_SUGGESTIONS = 3

_PROMPT_LINES = [
    "Based on this conversation:",
    "User asked: {user_query}",
    "Assistant answered: {bot_response}",
    "",
    "Task:",
    "You are helping a university chatbot.",
    "Suggest {max} relevant follow-up questions"
    " a student would realistically ask next.",
    "",
    "Rules:",
    "- Directly related to the answer",
    "- Avoid generic questions",
    "- Each under 10 words",
    "- One question per line",
    "- No numbering or bullets",
    "- Output ONLY the questions",
]
PROMPT_TEMPLATE = "\n".join(_PROMPT_LINES)


class SuggestionRequest(BaseModel):
    bot_response: str
    user_query: str


class SuggestionResponse(BaseModel):
    suggestions: list[str]


@router.post("", response_model=SuggestionResponse)
def get_suggestions(req: SuggestionRequest):
    """Generate follow-up question suggestions."""
    questions: list[str] = []
    prompt = PROMPT_TEMPLATE.format(
        user_query=req.user_query,
        bot_response=req.bot_response,
        max=MAX_SUGGESTIONS,
    )

    try:
        raw = generate_answer(prompt)
        lines = raw.strip().split("\n")
        for line in lines:
            clean = line.strip()
            if not clean:
                continue
            questions.append(clean)
            if len(questions) == MAX_SUGGESTIONS:
                break
    except Exception as exc:
        logging.error("Suggestions failed: %s", exc)

    return SuggestionResponse(suggestions=questions)
