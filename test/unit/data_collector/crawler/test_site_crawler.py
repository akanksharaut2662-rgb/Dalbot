import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from data_collector.crawler import site_crawler
import pytest


EXPECTED_TOTAL_FILES = 2

@pytest.mark.unit
def _write_json(path: Path, payload: dict):
    path.write_text(json.dumps(payload), encoding="utf-8")

@pytest.mark.unit
def _seed_existing_outputs(pages_dir: Path, files_dir: Path):
    existing_pages_path = pages_dir / "programs_pages.json"
    existing_page_payload = {
        "pages": [
            {
                "url": "https://x/old",
                "title": "Old",
                "main_content": ["content"],
            }
        ]
    }
    _write_json(existing_pages_path, existing_page_payload)

    existing_files_path = files_dir / "programs_file_links.json"
    existing_files_payload = {
        "files": [
            {
                "file_url": "https://x/existing.pdf",
                "source_page": "https://x/old",
                "file_type": ".pdf",
                "discovered_at": "t",
            }
        ]
    }
    _write_json(existing_files_path, existing_files_payload)
    return existing_pages_path, existing_files_path

@pytest.mark.unit
def _build_execute_output():
    page_item = {
        "url": "https://x/new",
        "title": "New",
        "headings": [],
        "main_content": ["new"],
        "links": [],
    }
    file_item = {
        "file_url": "https://x/new.pdf",
        "source_page": "https://x/new",
        "file_type": ".pdf",
        "discovered_at": "now",
    }
    execute_pages = [page_item]
    execute_files = [file_item]
    return execute_pages, execute_files

@pytest.mark.unit
def test_load_data_and_hash(tmp_path):
    data_file = tmp_path / "pages.json"
    payload = {"pages": [{"url": "https://x", "title": "A", "main_content": ["B"]}]}
    data_file.write_text(json.dumps(payload), encoding="utf-8")

    loaded = site_crawler.load_existing_data(data_file)
    assert loaded["pages"][0]["url"] == "https://x"

    h1 = site_crawler.create_page_hash(payload["pages"][0])
    h2 = site_crawler.create_page_hash(payload["pages"][0])
    assert h1 == h2

@pytest.mark.unit
def test_merge_data_states():
    existing = [
        {
            "url": "https://x/a",
            "title": "A",
            "main_content": ["old"],
        }
    ]
    updated_page = {
        "url": "https://x/a",
        "title": "A",
        "main_content": ["new"],
    }
    new_page = {
        "url": "https://x/b",
        "title": "B",
        "main_content": ["b"],
    }
    new = [updated_page, new_page]

    merged = site_crawler.merge_scraped_data(existing, new)
    urls = {p["url"] for p in merged}

    assert urls == {"https://x/a", "https://x/b"}

@pytest.mark.unit
def test_fetch_seed_urls_outcomes():
    xml_lines = [
        "<urlset>",
        "<url><loc>https://www.dal.ca/academics/programs/cs.html</loc></url>",
        "<url><loc>https://www.dal.ca/news/abc.html</loc></url>",
        "</urlset>",
    ]
    xml = "\n".join(xml_lines)

    response = MagicMock()
    response.content = xml.encode("utf-8")
    response.raise_for_status = MagicMock()

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        seeds = site_crawler.fetch_seed_urls_from_sitemap("programs")
    assert any("academics/programs" in s for s in seeds)

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        assert site_crawler.fetch_seed_urls_from_sitemap("unknown") == []

    with patch(
        "data_collector.crawler.site_crawler.requests.get",
        side_effect=Exception("net"),
    ):
        assert site_crawler.fetch_seed_urls_from_sitemap("programs") == []

@pytest.mark.unit
def test_scrape_page_outcomes():
    html_lines = [
        "<html>",
        "<head><title>Title</title></head>",
        "<body>",
        "<nav>ignore</nav>",
        "<h1>Heading</h1>",
        "<p>Paragraph one</p>",
        '<a href="http://example.com/a.pdf">A</a>',
        '<a href="/relative">R</a>',
        "</body>",
        "</html>",
    ]
    html = "\n".join(html_lines)
    response = MagicMock()
    response.text = html
    response.raise_for_status = MagicMock()

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        page = site_crawler.scrape_page("https://www.dal.ca/x")

    assert page["title"] == "Title"
    assert "Heading" in page["headings"]
    assert "Paragraph one" in page["main_content"]
    assert page["links"] == ["http://example.com/a.pdf"]

    with patch(
        "data_collector.crawler.site_crawler.requests.get",
        side_effect=Exception("boom"),
    ):
        assert site_crawler.scrape_page("https://www.dal.ca/x") is None

@pytest.mark.unit
def test_initial_and_deep_crawl():
    seed_urls = ["https://www.dal.ca/a", "https://www.dal.ca/b"]

    initial_side_effect = [
        {"url": seed_urls[0], "links": ["https://www.dal.ca/c/"]},
        None,
    ]
    with patch(
        "data_collector.crawler.site_crawler.scrape_page",
        side_effect=initial_side_effect,
    ):
        with patch("data_collector.crawler.site_crawler.time.sleep", return_value=None):
            initial = site_crawler.scrape_initial_pages(seed_urls)

    assert len(initial) == 1

    normalized = site_crawler.normalize_url("https://www.dal.ca/a", "https://www.dal.ca/c/")
    assert normalized == "https://www.dal.ca/c"

    links = site_crawler.extract_internal_links(initial, "programs")
    assert "https://www.dal.ca/c" in links

    already = site_crawler.get_already_scraped_urls(initial)
    deep_page = {"url": "https://www.dal.ca/c", "links": []}
    with patch(
        "data_collector.crawler.site_crawler.scrape_page",
        return_value=deep_page,
    ):
        with patch("data_collector.crawler.site_crawler.time.sleep", return_value=None):
            deep = site_crawler.deep_crawl_new_links(links, already, max_pages=10)

    assert len(deep) == 1

@pytest.mark.unit
def test_file_link_detection():
    assert site_crawler.is_file_link("https://x/a.pdf") is True
    assert site_crawler.is_file_link("https://x/a.html") is False

    pages = [
        {
            "url": "https://x/page",
            "links": [
                "https://x/file.pdf",
                "https://x/file.pdf",
                "https://x/page2",
            ],
        }
    ]
    files = site_crawler.extract_file_links(pages)

    assert len(files) == 1
    assert files[0]["file_type"] == ".pdf"

@pytest.mark.unit
def test_unified_scraper_save(tmp_path):
    pages_dir = tmp_path / "pages"
    files_dir = tmp_path / "files"
    pages_dir.mkdir(parents=True)
    files_dir.mkdir(parents=True)

    _, existing_files_path = _seed_existing_outputs(pages_dir, files_dir)
    execute_pages, execute_files = _build_execute_output()

    with patch.object(site_crawler, "PAGES_OUTPUT_DIR", pages_dir):
        with patch.object(site_crawler, "FILES_OUTPUT_DIR", files_dir):
            scraper = site_crawler.UnifiedDalScraper(
                scope="programs",
                max_pages=10,
                incremental=True,
            )
            with patch.object(
                scraper,
                "execute",
                return_value=(execute_pages, execute_files),
            ):
                out_path = scraper.save_results()

    assert Path(out_path).exists()
    saved_pages = json.loads(Path(out_path).read_text(encoding="utf-8"))
    assert saved_pages["scope"] == "programs"
    assert saved_pages["total_pages"] >= 1

    saved_files = json.loads(existing_files_path.read_text(encoding="utf-8"))
    assert saved_files["total_files"] == EXPECTED_TOTAL_FILES
