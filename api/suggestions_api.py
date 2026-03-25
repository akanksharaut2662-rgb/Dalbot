from fastapi import APIRouter
from pydantic import BaseModel
from agent.llm_client import generate_answer
import logging

router = APIRouter(prefix="/suggestions", tags=["suggestions"])

class SuggestionRequest(BaseModel):
    bot_response: str
    user_query: str

class SuggestionResponse(BaseModel):
    suggestions: list[str]

@router.post("", response_model=SuggestionResponse)
def get_suggestions(request: SuggestionRequest):
    questions = []
    prompt = f"""Based on this conversation:
User asked: {request.user_query}
Assistant answered: {request.bot_response}

Task:
You are helping a university chatbot. Suggest 3 relevant follow-up questions a student would realistically ask next.

Rules:
- Questions must be directly related to the assistant’s answer
- Avoid generic questions
- Each question must be under 10 words
- One question per line
- No numbering or bullets
- Output ONLY the questions"""

    try:
        raw = generate_answer(prompt)
        print("=== RAW AI OUTPUT ===")
        print(raw) 
        print("====================")

        lines = [l.strip() for l in raw.strip().split("\n") if l.strip()]
        questions = []
        for l in lines:
                questions.append(l)
                if len(questions) == 3:
                    break
        print("Suggestions generated:", questions) 
    except Exception as e:
        logging.error("Suggestions generation failed: %s", e)
        
    return SuggestionResponse(suggestions=questions)