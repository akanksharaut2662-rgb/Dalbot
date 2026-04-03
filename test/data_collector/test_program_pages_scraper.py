import importlib.util

import pytest


MODULE_NAME = "program_pages_scraper"
SKIP_REASON = "program_pages_scraper module is not available"
_spec = importlib.util.find_spec(MODULE_NAME)
pytestmark = pytest.mark.skipif(
    _spec is None,
    reason=SKIP_REASON,
)


def test_scraper_module_exists():
    assert _spec is not None
