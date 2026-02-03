import json
import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_FILE = os.path.join(BASE_DIR, "output", "graduate_program_urls.json")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "graduate_pages_content.json")

os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Dalhousie-Academic-Chatbot/1.0 (Educational Project)"
}

CRAWL_DELAY = 1.5  # seconds (polite crawling)

def load_seed_urls():
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
    
def fetch_page(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"Failed to fetch {url}: {e}")
        return None


def extract_page_content(html, url):
    soup = BeautifulSoup(html, "html.parser")

    # Remove navigation, footer, scripts, styles
    for tag in soup(["nav", "footer", "script", "style", "aside"]):
        tag.decompose()

    title = soup.title.get_text(strip=True) if soup.title else ""

    headings = []
    for h in soup.find_all(["h1", "h2", "h3"]):
        headings.append(h.get_text(strip=True))

    paragraphs = []
    for p in soup.find_all("p"):
        text = p.get_text(strip=True)
        if text:
            paragraphs.append(text)

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            links.append(href)

    return {
        "url": url,
        "title": title,
        "headings": headings,
        "main_content": paragraphs,
        "links": links
    }


def crawl_pages(urls):
    all_pages_data = []

    for idx, url in enumerate(urls, start=1):
        print(f"[{idx}/{len(urls)}] Crawling: {url}")

        html = fetch_page(url)
        if not html:
            continue

        page_data = extract_page_content(html, url)
        all_pages_data.append(page_data)

        time.sleep(1)  # polite crawling

    return all_pages_data

def save_content_to_json(data):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"Saved {len(data)} pages to {OUTPUT_FILE}")


if __name__ == "__main__":
    print("Loading graduate program URLs")
    urls = load_seed_urls()

    print(f"Total URLs to crawl: {len(urls)}")
    scraped_data = crawl_pages(urls)

    save_content_to_json(scraped_data)


