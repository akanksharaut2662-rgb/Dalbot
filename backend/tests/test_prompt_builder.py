import sys
import os
import pytest
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from agent.prompt_builder import build_prompt


def test_prompt_contains_query_and_context():
    query = "How do I check my timetable?"
    
    context_chunks = [
        "Students can view their timetable through Dal Online.",
        "Login to Dal Online and navigate to Student Records."
    ]

    prompt = build_prompt(query, context_chunks)

    # Check query is included
    assert "How do I check my timetable?" in prompt

    # Check context is included
    assert "Students can view their timetable through Dal Online." in prompt
    assert "Login to Dal Online and navigate to Student Records." in prompt

    # Check instruction text exists
    assert "Use the context below to answer the student's question" in prompt