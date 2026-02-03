import sys
import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from data_collector.src.admin_service_recursive_scraper import (
    is_admin_service_url,
    extract_internal_links
)


def test_valid_admin_url():
    url = "https://www.dal.ca/dept/hr.html"
    assert is_admin_service_url(url) is True


def test_invalid_admin_url():
    url = "https://www.dal.ca/news/2024/update.html"
    assert is_admin_service_url(url) is False


def test_extract_internal_links():
    html = """
    <html>
        <body>
            <a href="/dept/hr.html">HR</a>
            <a href="/dept/facilities.html">Facilities</a>
            <a href="/news/update.html">News</a>
        </body>
    </html>
    """
    base_url = "https://www.dal.ca/dept/hr.html"
    links = extract_internal_links(html, base_url)

    assert "https://www.dal.ca/dept/hr.html" in links
    assert "https://www.dal.ca/dept/facilities.html" in links
    assert all("news" not in link for link in links)
