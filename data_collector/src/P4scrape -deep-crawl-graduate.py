import json
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SEED_FILE = os.path.join(BASE_DIR, "output", "graduate_internal_links_unique.json")
SCRAPED_FILE = os.path.join(BASE_DIR, "output", "graduate_pages_content.json")
OUTPUT_FILE = os.path.join(BASE_DIR, "output", "graduate_pages_content_extended.json")

HEADERS = {"User-Agent": "Mozilla/5.0"}


def load_json(path):
    """
    Loads JSON data from disk.
    Used for reading seed URLs and previously scraped pages.
    """
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_page_content(url):
    """
    Fetches a web page and extracts title, headings, body text, and internal links.
    This mirrors the logic used in graduate pages content for consistency.
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return None

    soup = BeautifulSoup(response.text, "html.parser")

    title = soup.title.text.strip() if soup.title else ""

    headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])]

    paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]
    main_content = " ".join(paragraphs)

    links = [
        a.get("href")
        for a in soup.find_all("a", href=True)
        if not a.get("href").startswith("#")
    ]

    return {
        "url": url,
        "title": title,
        "headings": headings,
        "main_content": main_content,
        "links": links,
    }


def get_already_scraped_urls(scraped_pages):
    """
    Builds a set of URLs already scraped to avoid duplicates.
    """
    return {page["url"] for page in scraped_pages}


if __name__ == "__main__":
    print("Loading previously scraped pages in graduate pages content")
    scraped_pages = load_json(SCRAPED_FILE)

    scraped_urls = get_already_scraped_urls(scraped_pages)

    print("Loading new internal links graduate internal links")
    seed_urls = load_json(SEED_FILE)

    urls_to_scrape = [u for u in seed_urls if u not in scraped_urls]

    print(f"New pages to scrape: {len(urls_to_scrape)}")

    new_pages = []

    for idx, url in enumerate(urls_to_scrape, 1):
        print(f"[{idx}/{len(urls_to_scrape)}] Scraping: {url}")
        page_data = extract_page_content(url)
        if page_data:
            new_pages.append(page_data)

    all_pages = scraped_pages + new_pages

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_pages, f, indent=2)

    print("Extended scraping complete.")
    print(f"Total pages stored: {len(all_pages)}")
