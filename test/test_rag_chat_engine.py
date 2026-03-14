"""
TDD tests for RAG chat engine (context building, chunk cleaning, answer extraction, get_reply).
Run from project root: python -m unittest test.test_rag_chat_engine
"""

import sys
import os
import unittest
from unittest.mock import patch, MagicMock

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.chat_engine import (
    _build_context,
    _clean_chunk_text,
    _extract_answer_from_top_chunk,
    _format_sources,
    get_reply,
)


class TestBuildContext(unittest.TestCase):
    """Tests for _build_context: concatenate chunk texts up to max_chars."""

    def test_joins_chunks_with_separator(self):
        results = [
            {"chunk_text": "First chunk."},
            {"chunk_text": "Second chunk."},
        ]
        out = _build_context(results, max_chars=500)
        self.assertIn("First chunk.", out)
        self.assertIn("Second chunk.", out)
        self.assertIn("---", out)

    def test_respects_max_chars(self):
        results = [
            {"chunk_text": "A" * 200},
            {"chunk_text": "B" * 200},
        ]
        out = _build_context(results, max_chars=250)
        self.assertLessEqual(len(out), 250 + 50)  # some separator len

    def test_empty_results_returns_empty_string(self):
        self.assertEqual(_build_context([]), "")


class TestCleanChunkText(unittest.TestCase):
    """Tests for _clean_chunk_text: remove nav/breadcrumb lines."""

    def test_removes_very_short_lines(self):
        text = "Home\nPrograms\nThis is a proper sentence with enough content here."
        out = _clean_chunk_text(text)
        self.assertNotIn("Home", out)
        self.assertIn("This is a proper sentence", out)

    def test_keeps_substantial_lines(self):
        text = "The Computer Science program at Dalhousie offers many courses."
        self.assertEqual(_clean_chunk_text(text).strip(), text)

    def test_strips_whitespace(self):
        text = "  Good content here.  \n\n  "
        self.assertIn("Good content", _clean_chunk_text(text))


class TestExtractAnswerFromTopChunk(unittest.TestCase):
    """Tests for _extract_answer_from_top_chunk: prefer page results, truncate at max_chars."""

    def test_prefers_page_source_over_file(self):
        results = [
            {"chunk_text": "From file.", "source_type": "file"},
            {"chunk_text": "From page.", "source_type": "page"},
        ]
        out = _extract_answer_from_top_chunk(results, max_chars=500)
        self.assertIn("From page.", out)

    def test_uses_first_chunk_when_no_page(self):
        results = [
            {"chunk_text": "Only file content here.", "source_type": "file"},
        ]
        out = _extract_answer_from_top_chunk(results, max_chars=500)
        self.assertIn("Only file content", out)

    def test_truncates_at_sentence_when_over_max_chars(self):
        long_text = "First sentence. " + "word " * 200 + "Last sentence."
        results = [{"chunk_text": long_text, "source_type": "page"}]
        out = _extract_answer_from_top_chunk(results, max_chars=100)
        self.assertLessEqual(len(out), 650)  # max_chars=600 + some buffer

    def test_empty_results_returns_empty_string(self):
        self.assertEqual(_extract_answer_from_top_chunk([]), "")


class TestFormatSources(unittest.TestCase):
    """Tests for _format_sources: dedupe by (url, title), format as bullet list."""

    def test_dedupes_by_url_and_title(self):
        sources = [
            {"url": "https://a.com", "title": "A", "category": "Programs"},
            {"url": "https://a.com", "title": "A", "category": "Programs"},
        ]
        out = _format_sources(sources)
        self.assertEqual(out.count("https://a.com"), 1)

    def test_includes_url_title_category(self):
        sources = [{"url": "https://dal.ca/x", "title": "Test", "category": "Fees"}]
        out = _format_sources(sources)
        self.assertIn("https://dal.ca/x", out)
        self.assertIn("Test", out)
        self.assertIn("Fees", out)

    def test_empty_sources_returns_no_sources_message(self):
        out = _format_sources([])
        self.assertIn("No sources", out)


class TestGetReply(unittest.TestCase):
    """Tests for get_reply: no results, fallback answer, Groq answer when key set."""

    @patch("agent.chat_engine.search")
    def test_no_results_returns_fallback_message_and_empty_sources(self, mock_search):
        mock_search.return_value = []
        out = get_reply("nonexistent query")
        self.assertIn("couldn't find relevant", out["text"])
        self.assertEqual(out["sources"], [])

    @patch("agent.chat_engine.generate_answer")
    @patch("agent.chat_engine.llm_available")
    @patch("agent.chat_engine.search")
    def test_with_results_and_no_groq_key_returns_top_chunk_answer(self, mock_search, mock_llm, mock_gen):
        mock_llm.return_value = False
        mock_search.return_value = [
            {"chunk_text": "Dalhousie offers a CS program.", "url": "https://dal.ca/cs", "title": "CS", "category": "Programs", "source_type": "page"},
        ]
        out = get_reply("computer science")
        self.assertIn("Here's what I found", out["text"])
        self.assertIn("Dalhousie", out["text"])
        self.assertEqual(len(out["sources"]), 1)
        self.assertEqual(out["sources"][0]["url"], "https://dal.ca/cs")

    @patch("agent.chat_engine.generate_answer")
    @patch("agent.chat_engine.llm_available")
    @patch("agent.chat_engine.search")
    def test_with_groq_key_returns_generated_answer_and_sources(self, mock_search, mock_llm, mock_gen):
        mock_llm.return_value = True
        mock_gen.return_value = "The CS program is excellent."
        mock_search.return_value = [
            {"chunk_text": "Some context.", "url": "https://dal.ca/cs", "title": "CS", "category": "Programs", "source_type": "page"},
        ]
        out = get_reply("tell me about CS")
        self.assertIn("Here's what I found", out["text"])
        self.assertIn("The CS program is excellent.", out["text"])
        self.assertEqual(len(out["sources"]), 1)
        mock_gen.assert_called_once()

    @patch("agent.chat_engine.generate_answer")
    @patch("agent.chat_engine.llm_available")
    @patch("agent.chat_engine.search")
    def test_groq_returns_none_falls_back_to_top_chunk(self, mock_search, mock_llm, mock_gen):
        mock_llm.return_value = True
        mock_gen.return_value = None
        mock_search.return_value = [
            {"chunk_text": "Fallback chunk content here.", "url": "https://dal.ca/x", "title": "X", "category": "General", "source_type": "page"},
        ]
        out = get_reply("query")
        self.assertIn("Fallback chunk content", out["text"])
        self.assertEqual(len(out["sources"]), 1)


if __name__ == "__main__":
    unittest.main()
