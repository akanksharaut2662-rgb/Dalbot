from fastapi import APIRouter
from pydantic import BaseModel
from agent.llm_client import generate_answer

router = APIRouter(prefix="/suggestions", tags=["suggestions"])

class SuggestionRequest(BaseModel):
    bot_response: str
    user_query: str

class SuggestionResponse(BaseModel):
    suggestions: list[str]

@router.post("", response_model=SuggestionResponse)
def get_suggestions(request: SuggestionRequest):
    prompt = f"""Based on this conversation:
User asked: {request.user_query}
Assistant answered: {request.bot_response}

You are helping a university chatbot.

Context:
User asked: {request.user_query}
Assistant answered: {request.bot_response}

Task:
Suggest 3 relevant follow-up questions a student would realistically ask next.

Rules:
- Questions must be directly related to the assistant’s answer
- Avoid generic questions
- Each question must be under 10 words
- One question per line
- No numbering or bullets
- Output ONLY the questions"""

    try:
        raw = generate_answer(prompt)
        lines = [l.strip() for l in raw.strip().split("\n") if l.strip()]
        questions = []

        for l in lines:
            if "?" in l:
                questions.append(l)
            if len(questions) == 3:
                break
    except Exception:
        return SuggestionResponse(suggestions=questions)