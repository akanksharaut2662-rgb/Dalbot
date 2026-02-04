"""
Shared config for the data-collector. Change these values so the same
setup works for all contributors (paths, timeouts, output location).
"""
from pathlib import Path

# Project root: two levels up from this file (data-collector/src -> group03)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Where to save scraped data (relative to project root). Everyone gets the same path.
OUTPUT_DIR = PROJECT_ROOT / "database"
OUTPUT_FILENAME = "scraped_pages.json"

# Request behaviour: change timeout/delay if the site or your network needs it
REQUEST_TIMEOUT_SECONDS = 10
REQUEST_DELAY_SECONDS = 5

# User-Agent sent with requests. Use one identifier so the site sees a known bot.
USER_AGENT = "DalhousieNavBot/1.0 (navigation chatbot data collection)"

# Max characters for the page summary stored per page. Change if you need longer/shorter snippets.
SUMMARY_MAX_LENGTH = 300

# Max links stored per page. Keep low (e.g. 15) so LLM context stays small; page url + contacts are enough for most answers.
LINKS_MAX = 15

# Max contacts (emails + phones) stored per page. Keeps contact list from growing too large.
CONTACTS_MAX = 50

# Max characters for the combined "content_for_matching" field (title + h1 + headings + summary).
# Use this field for retrieval/embedding so the LLM only sees the most relevant pages.
CONTENT_FOR_MATCHING_MAX_LENGTH = 600
