import sys
import os
import pytest
from unittest.mock import patch, Mock
from collections import deque

# ---------- PATH FIX (CRITICAL) ----------
sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), "../data_collector/src"))
)

import program_pages_scraper as scraper


# ---------------- FIXTURES ---------------- #

@pytest.fixture
def fake_sitemap_xml():
    return """
    <urlset>
        <url><loc>https://www.dal.ca/academics/programs/cs.html</loc></url>
        <url><loc>https://www.dal.ca/academics/programs/engineering.html</loc></url>
        <url><loc>https://www.dal.ca/academics/programs/english.html</loc></url>
        <url><loc>https://www.dal.ca/news/test.html</loc></url>
    </urlset>
    """


@pytest.fixture
def fake_html_main_page():
    return """
    <html>
        <head><title>Computer Science</title></head>
        <body>
            <main>
                <h1>Computer Science</h1>
                <h2>Program Overview</h2>
                <p>This program teaches computing theory and advanced software development concepts for modern systems.</p>

                <a href="/academics/programs/cs/courses.html">Courses</a>
                <a href="/academics/programs/cs/admission.html">Admission</a>
                <a href="https://google.com">External</a>
            </main>
        </body>
    </html>
    """


@pytest.fixture
def fake_html_inner_page():
    return """
    <html>
        <head><title>Courses</title></head>
        <body>
            <main>
                <h1>Courses</h1>
                <p>Detailed course list and descriptions for all years.</p>

                <a href="/academics/programs/cs/courses/ai.html">AI Course</a>
            </main>
        </body>
    </html>
    """


@pytest.fixture
def fake_html_inner_inner_page():
    return """
    <html>
        <head><title>AI Course</title></head>
        <body>
            <main>
                <h1>Artificial Intelligence</h1>
                <p>This course introduces machine learning, neural networks, and AI systems design.</p>
            </main>
        </body>
    </html>
    """


# ---------------- UNIT TESTS ---------------- #

@patch("program_pages_scraper.requests.get")
def test_fetch_program_urls_from_sitemap(mock_get, fake_sitemap_xml):
    mock_resp = Mock()
    mock_resp.content = fake_sitemap_xml.encode()
    mock_resp.raise_for_status = Mock()
    mock_get.return_value = mock_resp

    urls = scraper.fetch_program_urls_from_sitemap()

    assert len(urls) == 3
    assert all(url.startswith(scraper.PROGRAM_PREFIX) for url in urls)


@patch("program_pages_scraper.requests.get")
def test_scrape_page_content_extraction(mock_get, fake_html_main_page):
    mock_resp = Mock()
    mock_resp.text = fake_html_main_page
    mock_resp.content = fake_html_main_page.encode()
    mock_resp.raise_for_status = Mock()
    mock_get.return_value = mock_resp

    url = "https://www.dal.ca/academics/programs/cs.html"
    data = scraper.scrape_page(url)

    assert data["title"] == "Computer Science"
    assert "Computer Science" in data["headings"]
    assert len(data["content"]) > 50
    assert any("courses.html" in l for l in data["links"])


@patch("program_pages_scraper.requests.get")
def test_external_links_filtered(mock_get, fake_html_main_page):
    mock_resp = Mock()
    mock_resp.text = fake_html_main_page
    mock_resp.content = fake_html_main_page.encode()
    mock_resp.raise_for_status = Mock()
    mock_get.return_value = mock_resp

    url = "https://www.dal.ca/academics/programs/cs.html"
    data = scraper.scrape_page(url)

    assert not any("google.com" in l for l in data["links"])


# ---------------- RECURSIVE LOGIC TESTS ---------------- #

@patch("program_pages_scraper.requests.get")
def test_recursive_crawling_depth(mock_get, fake_html_main_page, fake_html_inner_page, fake_html_inner_inner_page):

    def side_effect(url, *args, **kwargs):
        mock_resp = Mock()
        if "ai.html" in url:
            mock_resp.text = fake_html_inner_inner_page
            mock_resp.content = fake_html_inner_inner_page.encode()
        elif "courses.html" in url:
            mock_resp.text = fake_html_inner_page
            mock_resp.content = fake_html_inner_page.encode()
        else:
            mock_resp.text = fake_html_main_page
            mock_resp.content = fake_html_main_page.encode()

        mock_resp.raise_for_status = Mock()
        return mock_resp

    mock_get.side_effect = side_effect

    seeds = ["https://www.dal.ca/academics/programs/cs.html"]
    results = scraper.crawl_program_pages(seeds)

    urls = [p["url"] for p in results]
    depths = [p["depth"] for p in results]

    assert "https://www.dal.ca/academics/programs/cs.html" in urls
    assert any("courses.html" in u for u in urls)
    assert any("ai.html" in u for u in urls)
    assert max(depths) >= 2


# ---------------- DATA STRUCTURE TESTS ---------------- #

def test_queue_behavior():
    q = deque([("url1", 0)])
    q.append(("url2", 1))

    u, d = q.popleft()
    assert u == "url1"
    assert d == 0


def test_depth_limit_constant():
    assert scraper.MAX_DEPTH == 15


def test_prefix_constant():
    assert scraper.PROGRAM_PREFIX == "https://www.dal.ca/academics/programs/"


# ---------------- ERROR HANDLING ---------------- #

@patch("program_pages_scraper.requests.get")
def test_scrape_page_network_error(mock_get):
    mock_get.side_effect = Exception("Network failure")

    data = scraper.scrape_page("https://www.dal.ca/academics/programs/test.html")
    assert data is None


# ---------------- LOOP PREVENTION ---------------- #

@patch("program_pages_scraper.requests.get")
def test_no_infinite_loop(mock_get):

    loop_html = """
    <html>
        <body>
            <main>
                <h1>Loop Page</h1>
                <p>This is a looping page with self link.</p>
                <a href="/academics/programs/cs.html">Self</a>
            </main>
        </body>
    </html>
    """

    def side_effect(url, *args, **kwargs):
        mock_resp = Mock()
        mock_resp.text = loop_html
        mock_resp.content = loop_html.encode()
        mock_resp.raise_for_status = Mock()
        return mock_resp

    mock_get.side_effect = side_effect

    seeds = ["https://www.dal.ca/academics/programs/cs.html"]
    results = scraper.crawl_program_pages(seeds)

    assert len(results) == 1


# ---------------- INTEGRATION TEST ---------------- #

@patch("program_pages_scraper.requests.get")
def test_full_pipeline(mock_get, fake_sitemap_xml, fake_html_main_page):

    def side_effect(url, *args, **kwargs):
        mock_resp = Mock()
        if url.endswith("sitemap.xml"):
            mock_resp.content = fake_sitemap_xml.encode()
        else:
            mock_resp.text = fake_html_main_page
            mock_resp.content = fake_html_main_page.encode()
        mock_resp.raise_for_status = Mock()
        return mock_resp

    mock_get.side_effect = side_effect

    seeds = scraper.fetch_program_urls_from_sitemap()
    results = scraper.crawl_program_pages(seeds)

    assert isinstance(results, list)
    assert len(results) > 0
    assert "page_type" in results[0]
    assert results[0]["page_type"] == "Individual Program Recursive Page"
