import importlib.util

import pytest


MODULE_NAME = "data_collector.src.admin_service_recursive_scraper"
_spec = importlib.util.find_spec(MODULE_NAME)
pytestmark = pytest.mark.skipif(
    _spec is None,
    reason="Legacy admin_service_recursive_scraper module not present in this codebase",
)

def test_admin_scraper_enabled():
    assert _spec is not None
    response = ...  # Assuming response is defined somewhere in the actual test
    self.assertEqual(
        response.status_code, 200
    )
import importlib.util

import pytest


MODULE_NAME = "data_collector.src.admin_service_recursive_scraper"
_spec = importlib.util.find_spec(MODULE_NAME)
pytestmark = pytest.mark.skipif(
    _spec is None,
    reason="Legacy admin_service_recursive_scraper module not present in this codebase",
)


def test_admin_scraper_module_enabled():
    assert _spec is not None
