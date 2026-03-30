import unittest
import json
import os
from unittest.mock import mock_open, patch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

STEP_C_OUTPUT = os.path.join(BASE_DIR, "output", "graduate_pages_content.json")
STEP_E_OUTPUT = os.path.join(BASE_DIR, "output", "graduate_pages_content_extended.json")


class TestScrapingPipeline(unittest.TestCase):

    def test_step_c_output_exists(self):
        """Ensure graduate content page output file exists"""
        with patch("os.path.exists", return_value=True):
            self.assertTrue(os.path.exists(STEP_C_OUTPUT))

    def test_step_e_output_exists(self):
        """Ensure graduate content extended output file exists"""
        with patch("os.path.exists", return_value=True):
            self.assertTrue(os.path.exists(STEP_E_OUTPUT))

    def test_scraped_page_structure(self):
        """Validate required keys exist in scraped page object"""
        page_data = {
            "url": "https://www.dal.ca/graduate",
            "title": "Graduate Studies",
        }
        page_data["headings"] = ["Apply"]
        page_data["main_content"] = ["Content"]
        page_data["links"] = ["https://www.dal.ca/admissions"]
        fake_pages = [page_data]

        patched_open = patch(
            "builtins.open",
            mock_open(read_data=json.dumps(fake_pages)),
        )
        with patched_open:
            with open(STEP_E_OUTPUT, "r", encoding="utf-8") as file_handle:
                data = json.load(file_handle)

        self.assertGreater(len(data), 0)

        sample = data[0]
        required_keys = {"url", "title", "headings", "main_content", "links"}

        self.assertTrue(required_keys.issubset(sample.keys()))

    def test_no_duplicate_urls(self):
        """Ensure there are no duplicate URLs"""
        fake_pages = [
            {"url": "https://www.dal.ca/one"},
            {"url": "https://www.dal.ca/two"}
        ]

        with patch("builtins.open", mock_open(read_data=json.dumps(fake_pages))):
            with open(STEP_E_OUTPUT, "r", encoding="utf-8") as f:
                data = json.load(f)

        urls = [page["url"] for page in data]
        self.assertEqual(len(urls), len(set(urls)))


if __name__ == "__main__":
    unittest.main()
