import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from data_collector.crawler import site_crawler


def test_load_existing_data_and_hash(tmp_path):
    data_file = tmp_path / "pages.json"
    payload = {"pages": [{"url": "https://x", "title": "A", "main_content": ["B"]}]}
    data_file.write_text(json.dumps(payload), encoding="utf-8")

    loaded = site_crawler.load_existing_data(data_file)
    assert loaded["pages"][0]["url"] == "https://x"

    h1 = site_crawler.create_page_hash(payload["pages"][0])
    h2 = site_crawler.create_page_hash(payload["pages"][0])
    assert h1 == h2


def test_merge_scraped_data_new_updated_unchanged():
    existing = [{"url": "https://x/a", "title": "A", "main_content": ["old"]}]
    new = [
        {"url": "https://x/a", "title": "A", "main_content": ["new"]},
        {"url": "https://x/b", "title": "B", "main_content": ["b"]},
    ]

    merged = site_crawler.merge_scraped_data(existing, new)
    urls = {p["url"] for p in merged}

    assert urls == {"https://x/a", "https://x/b"}


def test_fetch_seed_urls_from_sitemap_success_and_failures():
    xml = """
    <urlset>
      <url><loc>https://www.dal.ca/academics/programs/cs.html</loc></url>
      <url><loc>https://www.dal.ca/news/abc.html</loc></url>
    </urlset>
    """

    response = MagicMock()
    response.content = xml.encode("utf-8")
    response.raise_for_status = MagicMock()

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        seeds = site_crawler.fetch_seed_urls_from_sitemap("programs")
    assert any("academics/programs" in s for s in seeds)

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        assert site_crawler.fetch_seed_urls_from_sitemap("unknown") == []

    with patch("data_collector.crawler.site_crawler.requests.get", side_effect=Exception("net")):
        assert site_crawler.fetch_seed_urls_from_sitemap("programs") == []


def test_scrape_page_success_and_error():
    html = """
    <html>
      <head><title>Title</title></head>
      <body>
        <nav>ignore</nav>
        <h1>Heading</h1>
        <p>Paragraph one</p>
        <a href="http://example.com/a.pdf">A</a>
        <a href="/relative">R</a>
      </body>
    </html>
    """
    response = MagicMock()
    response.text = html
    response.raise_for_status = MagicMock()

    with patch("data_collector.crawler.site_crawler.requests.get", return_value=response):
        page = site_crawler.scrape_page("https://www.dal.ca/x")

    assert page["title"] == "Title"
    assert "Heading" in page["headings"]
    assert "Paragraph one" in page["main_content"]
    assert page["links"] == ["http://example.com/a.pdf"]

    with patch("data_collector.crawler.site_crawler.requests.get", side_effect=Exception("boom")):
        assert site_crawler.scrape_page("https://www.dal.ca/x") is None


def test_initial_scrape_extract_links_normalize_and_deep_crawl():
    seed_urls = ["https://www.dal.ca/a", "https://www.dal.ca/b"]

    with patch("data_collector.crawler.site_crawler.scrape_page", side_effect=[{"url": seed_urls[0], "links": ["https://www.dal.ca/c/"]}, None]):
        with patch("data_collector.crawler.site_crawler.time.sleep", return_value=None):
            initial = site_crawler.scrape_initial_pages(seed_urls)

    assert len(initial) == 1

    normalized = site_crawler.normalize_url("https://www.dal.ca/a", "https://www.dal.ca/c/")
    assert normalized == "https://www.dal.ca/c"

    links = site_crawler.extract_internal_links(initial, "programs")
    assert "https://www.dal.ca/c" in links

    already = site_crawler.get_already_scraped_urls(initial)
    with patch("data_collector.crawler.site_crawler.scrape_page", return_value={"url": "https://www.dal.ca/c", "links": []}):
        with patch("data_collector.crawler.site_crawler.time.sleep", return_value=None):
            deep = site_crawler.deep_crawl_new_links(links, already, max_pages=10)

    assert len(deep) == 1


def test_file_link_detection_and_extraction():
    assert site_crawler.is_file_link("https://x/a.pdf") is True
    assert site_crawler.is_file_link("https://x/a.html") is False

    pages = [
        {"url": "https://x/page", "links": ["https://x/file.pdf", "https://x/file.pdf", "https://x/page2"]}
    ]
    files = site_crawler.extract_file_links(pages)

    assert len(files) == 1
    assert files[0]["file_type"] == ".pdf"


def test_unified_scraper_execute_and_save_results(tmp_path):
    pages_dir = tmp_path / "pages"
    files_dir = tmp_path / "files"
    pages_dir.mkdir(parents=True)
    files_dir.mkdir(parents=True)

    existing_pages_path = pages_dir / "programs_pages.json"
    existing_pages_path.write_text(
        json.dumps({"pages": [{"url": "https://x/old", "title": "Old", "main_content": ["content"]}]}),
        encoding="utf-8",
    )

    existing_files_path = files_dir / "programs_file_links.json"
    existing_files_path.write_text(
        json.dumps({"files": [{"file_url": "https://x/existing.pdf", "source_page": "https://x/old", "file_type": ".pdf", "discovered_at": "t"}]}),
        encoding="utf-8",
    )

    with patch.object(site_crawler, "PAGES_OUTPUT_DIR", pages_dir):
        with patch.object(site_crawler, "FILES_OUTPUT_DIR", files_dir):
            scraper = site_crawler.UnifiedDalScraper(scope="programs", max_pages=10, incremental=True)

            with patch.object(scraper, "execute", return_value=(
                [{"url": "https://x/new", "title": "New", "headings": [], "main_content": ["new"], "links": []}],
                [{"file_url": "https://x/new.pdf", "source_page": "https://x/new", "file_type": ".pdf", "discovered_at": "now"}],
            )):
                out_path = scraper.save_results()

    assert Path(out_path).exists()
    saved_pages = json.loads(Path(out_path).read_text(encoding="utf-8"))
    assert saved_pages["scope"] == "programs"
    assert saved_pages["total_pages"] >= 1

    saved_files = json.loads(existing_files_path.read_text(encoding="utf-8"))
    assert saved_files["total_files"] == 2
