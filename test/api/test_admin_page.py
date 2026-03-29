"""
TDD tests for Feature: Frontend /admin page.
The app must have a /admin page that prompts for a passphrase,
stores it in sessionStorage, and shows a Refresh button that
sends the key as X-Admin-Key header.

"""

import os
import unittest

ADMIN_PAGE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "frontend", "src", "app", "admin", "page.js"
)


class TestAdminPageExists(unittest.TestCase):
    """A Next.js /admin route must exist."""

    def test_admin_page_file_exists(self):
        self.assertTrue(
            os.path.isfile(ADMIN_PAGE_PATH),
            f"Admin page not found at {ADMIN_PAGE_PATH}",
        )


class TestAdminPageContent(unittest.TestCase):
    """The admin page must prompt for a passphrase and include a refresh trigger."""

    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(ADMIN_PAGE_PATH):
            raise unittest.SkipTest("Admin page file does not exist yet")
        with open(ADMIN_PAGE_PATH, encoding="utf-8") as f:
            cls.source = f.read()

    def test_page_references_session_storage(self):
        """Passphrase should be stored in sessionStorage."""
        self.assertIn("sessionStorage", self.source)

    def test_page_sends_x_admin_key_header(self):
        """Refresh request must include X-Admin-Key header."""
        self.assertIn("X-Admin-Key", self.source)

    def test_page_has_passphrase_input(self):
        """Page must have an input for the admin passphrase."""
        self.assertIn("passphrase", self.source.lower())

    def test_page_has_refresh_button(self):
        """Page must have a button to trigger a data refresh."""
        self.assertIn("Refresh", self.source)


if __name__ == "__main__":
    unittest.main()
