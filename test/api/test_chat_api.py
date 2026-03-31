"""
TDD tests for Chat API (POST /chat): validation, navigation match, response shape.
Run from project root: python -m unittest test.test_chat_api
"""

import sys
import os
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient
from api.main import app


client = TestClient(app)


class TestChatEndpointValidation(unittest.TestCase):
    """POST /chat must receive a non-empty message."""

    def test_empty_message_returns_400(self):
        response = client.post("/chat", json={"message": ""})
        self.assertEqual(response.status_code, 400)

    def test_whitespace_msg_400(self):
        response = client.post("/chat", json={"message": "   \n\t  "})
        self.assertEqual(response.status_code, 400)

    def test_valid_message_returns_200(self):
        with patch("app_api.routes.chat.match_navigation", return_value=None), patch("app_api.routes.chat.get_reply") as mock_get_reply:
            mock_get_reply.return_value = {"text": "Test answer.", "sources": []}
            response = client.post("/chat", json={"message": "What programs do you offer?"})
            self.assertEqual(response.status_code, 200)

    def test_response_has_text_sources(self):
        with patch("app_api.routes.chat.match_navigation", return_value=None), patch("app_api.routes.chat.get_reply") as mock_get_reply:
            mock_get_reply.return_value = {
                "text": "Here is the answer.",
                "sources": [{"url": "https://dal.ca", "title": "Dal", "category": "General"}],
            }
            response = client.post("/chat", json={"message": "Hello"})
            data = response.json()
            self.assertIn("text", data)
            self.assertIn("sources", data)
            self.assertIsInstance(data["sources"], list)
            self.assertEqual(data["text"], "Here is the answer.")
            self.assertEqual(len(data["sources"]), 1)


class TestChatEndpointIntegration(unittest.TestCase):
    """Chat delegates to get_reply with correct arguments."""

    def test_passes_msg_and_history(self):
        with patch("app_api.routes.chat.match_navigation", return_value=None), patch("app_api.routes.chat.get_reply") as mock_get_reply:
            mock_get_reply.return_value = {"text": "Ok.", "sources": []}
            response = client.post(
                "/chat",
                json={
                    "message": "Programs?",
                    "session_id": "s1",
                    "history": [
                        {"role": "user", "text": "Hi"},
                        {"role": "assistant", "text": "Hello!"}
                    ],
                    "category": "Programs",
                },
            )
            self.assertEqual(response.status_code, 200)
            mock_get_reply.assert_called_once()
            call_kw = mock_get_reply.call_args[1]
            self.assertEqual(call_kw["query"], "Programs?")
            self.assertEqual(call_kw["context"]["session_id"], "s1")
            self.assertEqual(call_kw["category_filter"], "Programs")
            self.assertEqual(len(call_kw["context"]["conversation_history"]), 2)

    def test_passes_followup_and_other(self):
        with patch("app_api.routes.chat.match_navigation", return_value=None), patch("app_api.routes.chat.get_reply") as mock_get_reply:
            mock_get_reply.return_value = {"text": "Ok.", "sources": []}
            response = client.post(
                "/chat",
                json={
                    "message": "Tell me more",
                    "session_id": "s2",
                    "history": [
                        {"role": "user", "text": "I need help"}
                    ],
                    "follow_up_selections": ["Tuition", "Scholarships"],
                    "follow_up_other": "co-op options",
                },
            )
            self.assertEqual(response.status_code, 200)
            mock_get_reply.assert_called_once()
            call_kw = mock_get_reply.call_args[1]
            self.assertEqual(call_kw["follow_up"]["selections"], ["Tuition", "Scholarships"])
            self.assertEqual(call_kw["follow_up"]["other"], "co-op options")

    def test_skip_nav_match(self):
        with patch(
            "app_api.routes.chat.match_navigation", return_value=["Admissions", "Apply"]
        ) as mock_nav, patch("app_api.routes.chat.get_reply") as mock_get_reply:
            mock_get_reply.return_value = {"text": "Contextual answer", "sources": []}

            response = client.post(
                "/chat",
                json={
                    "message": "How about deadlines?",
                    "history": [
                        {"role": "user", "text": "I need admissions info"},
                        {"role": "assistant", "text": "I can help with that."}
                    ],
                },
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["text"], "Contextual answer")
            mock_get_reply.assert_called_once()
            mock_nav.assert_not_called()


class TestRootEndpoint(unittest.TestCase):
    """Root and health."""

    def test_root_returns_service_info(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("chat", str(data.get("endpoints", {})))


if __name__ == "__main__":
    unittest.main()
