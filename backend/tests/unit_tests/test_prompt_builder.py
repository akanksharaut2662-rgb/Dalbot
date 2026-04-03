import sys
import os
import pytest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from llm.prompt_builder import build_prompt

@pytest.mark.unit
def test_prompt_contains_query_and_context():
    query = "How do I check my timetable?"
    
    CONTEXT_1 = "Students can view their timetable through Dal Online."
    CONTEXT_2 = "Login to Dal Online and navigate to Student Records."
    context_chunks = [CONTEXT_1, CONTEXT_2]

    prompt = build_prompt(query, context_chunks)

    # Check query is included
    assert query in prompt

    # Check context is included
    assert CONTEXT_1 in prompt
    assert CONTEXT_2 in prompt

    # Check instruction text exists
    INSTRUCTION_TEXT = "Use ONLY the provided context to answer the student's question."
    assert INSTRUCTION_TEXT in prompt