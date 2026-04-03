"""
TDD tests for RAG chat engine (context building, chunk cleaning, answer extraction, get_reply).
Run from project root: python -m unittest test.test_rag_chat_engine
"""

import sys
import os
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from agent.chat_engine import (
    build_context,
    clean_chunk_text,
    extract_answer_from_top_chunk,
    format_sources,
    get_reply,
)

MAX_CHARS = 200

class TestBuildContext(unittest.TestCase):
    """Tests for _build_context: concatenate chunk texts up to max_chars."""

    def test_joins_chunks(self):
        results = [
            {"chunk_text": "First chunk."},
            {"chunk_text": "Second chunk."},
        ]
        out = build_context(results, max_chars=500)
        self.assertIn("First chunk.", out)
        self.assertIn("Second chunk.", out)
        self.assertIn("---", out)

    def test_respects_max_chars(self):
        results = [
            {"chunk_text": "A" * MAX_CHARS},
            {"chunk_text": "B" * MAX_CHARS},
        ]
        out = build_context(results, max_chars=250)
        self.assertLessEqual(len(out), 250 + 50)

    def test_empty_results(self):
        self.assertEqual(build_context([]), "")


class TestCleanChunkText(unittest.TestCase):
    """Tests for _clean_chunk_text: remove nav/breadcrumb lines."""

    def test_removes_very_short_lines(self):
        text = "Home\nPrograms\nThis is a proper sentence with enough content here."
        out = clean_chunk_text(text)
        self.assertNotIn("Home", out)
        self.assertIn("This is a proper sentence", out)

    def test_keeps_substantial_lines(self):
        text = "The Computer Science program at Dalhousie offers many courses."
        self.assertEqual(clean_chunk_text(text).strip(), text)

    def test_strips_whitespace(self):
        text = "  Good content here.  \n\n  "
        self.assertIn("Good content", clean_chunk_text(text))


class TestExtractAnswerFromTopChunk(unittest.TestCase):
    """Tests for _extract_answer_from_top_chunk: prefer page results, truncate at max_chars."""

    def test_page_source_preferred(self):
        results = [
            {"chunk_text": "From file.", "source_type": "file"},
            {"chunk_text": "From page.", "source_type": "page"},
        ]
        out = extract_answer_from_top_chunk(results, max_chars=500)
        self.assertIn("From page.", out)

    def test_first_chunk_no_page(self):
        results = [
            {"chunk_text": "Only file content here.", "source_type": "file"},
        ]
        out = extract_answer_from_top_chunk(results, max_chars=500)
        self.assertIn("Only file content", out)

    def test_truncate_at_sentence(self):
        long_text = (
            "First sentence. " + "word " * MAX_CHARS + "Last sentence."
        )
        results = [{"chunk_text": long_text, "source_type": "page"}]
        out = extract_answer_from_top_chunk(results, max_chars=100)
        self.assertLessEqual(len(out), 650)

    def test_empty_results(self):
        self.assertEqual(extract_answer_from_top_chunk([]), "")


class TestFormatSources(unittest.TestCase):
    """Tests for _format_sources: dedupe by (url, title), format as bullet list."""

    def test_dedupes_by_url_and_title(self):
        sources = [
            {
                "url": "https://a.com", 
                "title": "A", 
                "category": "Programs"
            },
            {
                "url": "https://a.com", 
                "title": "A", 
            "category": "Programs"
            },
        ]
        out = format_sources(sources)
        self.assertEqual(
            out.count("https://a.com"), 1
        )

    def test_includes_url_title_cat(self):
        sources = [{"url": "https://dal.ca/x", "title": "Test", "category": "Fees"}]
        out = format_sources(sources)
        self.assertIn("https://dal.ca/x", out)
        self.assertIn("Test", out)
        self.assertIn("Fees", out)

    def test_empty_sources_no_msg(self):
        out = format_sources([])
        self.assertIn("No sources", out)


class TestGetReply(unittest.TestCase):
    """Tests for get_reply: no results and top-chunk answer."""

    @patch("agent.chat_engine.generate_answer", side_effect=Exception("LLM unavailable"))
    @patch("agent.chat_engine.search")
    def test_clarify_prompt(self, mock_search, _mock_generate_answer):
        mock_search.return_value = [
            {
                "chunk_text": "Some broad content.",
                "url": "https://dal.ca/programs",
                "title": "Programs",
                "category": "Programs",
                "source_type": "page",
            }
        ]

        out = get_reply("Tell me about computer science at Dalhousie")

        self.assertIn("needs_clarification", out)
        self.assertTrue(out["needs_clarification"])
        self.assertIn("follow_up_options", out)
        self.assertGreaterEqual(len(out["follow_up_options"]), 3)
        self.assertTrue(
            all(opt.strip().endswith("?") for opt in out["follow_up_options"])
        )
        self.assertIn("narrow", out["text"].lower())

    @patch("agent.chat_engine.generate_answer", side_effect=Exception("LLM unavailable"))
    @patch("agent.chat_engine.search")
    def test_clean_topic(self, mock_search, _mock_generate_answer):
        mock_search.return_value = [
            {
                "chunk_text": "Campus life content.",
                "url": "https://dal.ca/campus",
                "title": "Campus",
                "category": "Campus",
                "source_type": "page",
            }
        ]

        out = get_reply("Tell me something about campus life")

        self.assertTrue(out["needs_clarification"])
        self.assertTrue(
            any("campus life" in opt.lower() for opt in out["follow_up_options"])
        )
        self.assertFalse(
            any("something campus" in opt.lower() for opt in out["follow_up_options"])
        )

    @patch("agent.chat_engine.generate_answer", side_effect=Exception("LLM unavailable"))
    @patch("agent.chat_engine.search")
    def test_campus_fallback(self, mock_search, _mock_generate_answer):
        mock_search.return_value = [
            {
                "chunk_text": "Campus life content.",
                "url": "https://dal.ca/campus",
                "title": "Campus",
                "category": "Campus",
                "source_type": "page",
            }
        ]

        out = get_reply("Tell me about campus life")
        opts = [o.lower() for o in out["follow_up_options"]]

        self.assertTrue(out["needs_clarification"])
        KEYWORDS = ["housing", "residence", "clubs", "facilities", "wellness", "safety"]

        has_expected_topic = any(
            any(k in opt for k in KEYWORDS)
            for opt in opts
        )
        self.assertTrue(has_expected_topic)

        has_admission = any("admission" in opt for opt in opts)
        self.assertFalse(has_admission)

        has_tuition = any("tuition" in opt for opt in opts)
        self.assertFalse(has_tuition)

    @patch("agent.chat_engine.generate_answer", side_effect=Exception("LLM unavailable"))
    @patch("agent.chat_engine.search")
    def test_clarify_again(self, mock_search, _mock_generate_answer):
        mock_search.return_value = []

        out = get_reply(
            "Tell me about campus life",
            context={
                "conversation_history": [
                    {"role": "user", "text": "Tell me about campus life"},
                    {"role": "assistant", "text": "Could you narrow this down?"},
                    {"role": "user", "text": "Tell me more"},
                ]
            },
        )

        self.assertTrue(out["needs_clarification"])
        self.assertGreaterEqual(len(out["follow_up_options"]), 3)

    @patch("agent.chat_engine.generate_answer")
    @patch("agent.chat_engine.search")
    def test_llm_clarify(self, mock_search, mock_generate_answer):
        mock_search.return_value = [
            {
                "chunk_text": "Broad content.",
                "url": "https://dal.ca/programs",
                "title": "Programs",
                "category": "Programs",
                "source_type": "page",
            }
        ]
        mock_generate_answer.return_value = (
            '["Do you want admission requirements for MSc Computer Science?",'
            '"Are you asking about tuition and funding for MSc Computer Science?",'
            '"Would you like course structure and duration details for MSc Computer Science?"]'
        )

        out = get_reply("Tell me about MSc Computer Science at Dalhousie")

        self.assertTrue(out["needs_clarification"])
        self.assertIn("MSc Computer Science", out["follow_up_options"][0])
        self.assertEqual(len(out["follow_up_options"]), 3)

    @patch("agent.chat_engine.search")
    def test_follow_up_opts(self, mock_search):
        mock_search.return_value = [
            {
                "chunk_text": "Admissions overview.",
                "url": "https://dal.ca/admissions",
                "title": "Admissions Deadlines",
                "category": "Admissions",
                "source_type": "page",
            },
            {
                "chunk_text": "Scholarship details.",
                "url": "https://dal.ca/scholarships",
                "title": "Scholarships and Funding",
                "category": "Money",
                "source_type": "page",
            },
        ]

        out = get_reply("admissions")

        self.assertIn("follow_up_options", out)
        self.assertEqual(
            out["follow_up_options"], [
                "Admissions Deadlines",
                "Scholarships and Funding",
            ]
        )

    @patch("agent.chat_engine.search")
    def test_refine_query(self, mock_search):
        mock_search.return_value = []

        get_reply(
            "Tell me more",
            follow_up={
                "selections": ["Tuition", "Scholarships"],
                "other": "co-op options"
            },
        )

        args, kwargs = mock_search.call_args
        self.assertEqual(
            args[0], "Tell me more | Tuition | Scholarships | co-op options"
        )
        self.assertEqual(kwargs["top_k"], 5)

    @patch("agent.chat_engine.search")
    def test_no_results(self, mock_search):
        mock_search.return_value = []
        out = get_reply("nonexistent query")
        self.assertIn("couldn't find relevant", out["text"])
        self.assertEqual(out["sources"], [])

    @patch("agent.chat_engine.search")
    def test_no_results_follow_up(self, mock_search):
        mock_search.return_value = []
        out = get_reply("admissions deadlines")

        self.assertIn("follow_up_options", out)
        self.assertGreaterEqual(len(out["follow_up_options"]), 1)
        self.assertTrue(
            any("admissions" in opt.lower() for opt in out["follow_up_options"])
        )

    @patch("agent.chat_engine.search")
    def test_with_results(self, mock_search):
        mock_search.return_value = [
            {"chunk_text": "Dalhousie offers a CS program.", "url": "https://dal.ca/cs", "title": "CS", "category": "Programs", "source_type": "page"},
        ]
        out = get_reply("computer science")
        self.assertIn("Here's what I found", out["text"])
        self.assertIn("Dalhousie", out["text"])
        self.assertEqual(len(out["sources"]), 1)
        self.assertEqual(out["sources"][0]["url"], "https://dal.ca/cs")

    @patch("agent.chat_engine.search")
    def test_sources_deduped(self, mock_search):
        mock_search.return_value = [
            {"chunk_text": "Chunk 1.", "url": "https://dal.ca/cs", "title": "CS", "category": "Programs", "source_type": "page"},
            {"chunk_text": "Chunk 2.", "url": "https://dal.ca/cs", "title": "CS", "category": "Programs", "source_type": "page"},
        ]
        out = get_reply("cs program")
        self.assertEqual(len(out["sources"]), 1)


if __name__ == "__main__":
    unittest.main()
