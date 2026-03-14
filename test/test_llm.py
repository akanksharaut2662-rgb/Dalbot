"""
TDD tests for LLM module: llm_available(), generate_answer(), _build_messages().
Run from project root: python -m unittest test.test_llm
"""

import sys
import os
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent import llm as llm_module


class TestLlmAvailable(unittest.TestCase):
    """llm_available() is True when GROQ_API_KEY is set."""

    def test_groq_key_set_returns_true(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test"}, clear=False):
            self.assertTrue(llm_module.llm_available())

    def test_no_key_returns_false(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False):
            self.assertFalse(llm_module.llm_available())


class TestGenerateAnswer(unittest.TestCase):
    """generate_answer() returns None for empty context or when Groq is unavailable."""

    def test_empty_context_returns_none(self):
        out = llm_module.generate_answer(context="", query="What is CS?")
        self.assertIsNone(out)

    def test_empty_query_with_context_returns_none(self):
        out = llm_module.generate_answer(context="Some context.", query="")
        self.assertIsNone(out)

    def test_whitespace_only_context_returns_none(self):
        out = llm_module.generate_answer(context="   \n  ", query="Hi")
        self.assertIsNone(out)

    @patch("agent.llm.llm_available", return_value=False)
    def test_no_groq_key_returns_none(self, _):
        out = llm_module.generate_answer(context="Dalhousie offers CS.", query="Tell me more.")
        self.assertIsNone(out)


class TestLlmBuildMessages(unittest.TestCase):
    """_build_messages produces system + user message with context and query."""

    def test_build_messages_includes_system_and_user(self):
        messages = llm_module._build_messages(context="C", query="Q")
        self.assertGreaterEqual(len(messages), 2)
        roles = [m["role"] for m in messages]
        self.assertIn("system", roles)
        self.assertIn("user", roles)
        user_msg = next(m for m in messages if m["role"] == "user")
        self.assertIn("C", user_msg["content"])
        self.assertIn("Q", user_msg["content"])

    def test_build_messages_includes_recent_history(self):
        history = [
            {"role": "user", "text": "Hi"},
            {"role": "assistant", "text": "Hello!"},
        ]
        messages = llm_module._build_messages(context="C", query="Q2", conversation_history=history)
        self.assertGreater(len(messages), 2)
        contents = " ".join(m.get("content", "") for m in messages)
        self.assertIn("Hi", contents)
        self.assertIn("Hello!", contents)


if __name__ == "__main__":
    unittest.main()
