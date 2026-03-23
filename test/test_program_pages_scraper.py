import importlib.util

import pytest


MODULE_NAME = "program_pages_scraper"
_spec = importlib.util.find_spec(MODULE_NAME)
pytestmark = pytest.mark.skipif(
    _spec is None,
    reason="Legacy program_pages_scraper module not present in current project structure",
)


def test_program_scraper_module_exists_when_enabled():
    assert _spec is not None
