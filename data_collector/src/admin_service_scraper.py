import json
import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import deque
from datetime import datetime

# ---------------- PATHS ---------------- #
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "admin_service_pages_content.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------- CONFIG ---------------- #
HEADERS = {
    "User-Agent": "Dalhousie-Academic-Chatbot/1.0 (Educational Project)"
}

SITEMAP_URL = "https://www.dal.ca/sitemap.xml"
ADMIN_PREFIX = "https://www.dal.ca/dept/"

MAX_DEPTH = 2
MAX_PAGES = 300
REQUEST_DELAY = 0.5
# -------------------------------------- #


# ---------- FETCH ADMIN SEED URLS ------- #
def fetch_admin_urls_from_sitemap():
    print("Fetching sitemap...")
    response = requests.get(SITEMAP_URL, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "xml")
    urls = [loc.text.strip() for loc in soup.find_all("loc")]

    admin_urls = [url for url in urls if url.startswith(ADMIN_PREFIX)]

    print(f"Admin/Service seed URLs found: {len(admin_urls)}")
    return list(set(admin_urls))
# --------------------------------------- #


# ---------- SCRAPE SINGLE PAGE ---------- #
def scrape_page(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "html.parser")
        main = soup.find("main") or soup.body

        title = soup.title.get_text(strip=True) if soup.title else "No Title"

        headings = [h.get_text(strip=True) for h in main.find_all(["h1", "h2", "h3"])]

        paragraphs = [
            p.get_text(strip=True)
            for p in main.find_all("p")
            if len(p.get_text(strip=True)) > 40
        ]

        links = []
        for a in soup.find_all("a", href=True):
            full_url = urljoin(url, a["href"])
            if full_url.startswith(ADMIN_PREFIX):
                parsed = urlparse(full_url)
                clean_url = parsed.scheme + "://" + parsed.netloc + parsed.path
                links.append(clean_url)

        return {
            "url": url,
            "title": title,
            "headings": headings,
            "content": " ".join(paragraphs),
            "links": list(set(links))
        }

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None
# --------------------------------------- #


# ---------- RECURSIVE CRAWLER ------------ #
def crawl_admin_pages(seed_urls):
    visited = set()
    queue = deque([(url, 0) for url in seed_urls])
    results = []

    while queue and len(results) < MAX_PAGES:
        current_url, depth = queue.popleft()

        if current_url in visited or depth > MAX_DEPTH:
            continue

        visited.add(current_url)
        print(f"Scraping depth {depth}: {current_url}")

        page_data = scrape_page(current_url)
        if page_data and page_data["content"]:
            page_data["depth"] = depth
            page_data["page_type"] = "Administrative / Service"
            results.append(page_data)

            if depth < MAX_DEPTH:
                for link in page_data["links"]:
                    if link not in visited:
                        queue.append((link, depth + 1))

        time.sleep(REQUEST_DELAY)

    return results
# --------------------------------------- #

# ---------- HELPERS FOR TESTING ---------- #

def is_admin_service_url(url: str) -> bool:
    """
    Check if URL belongs to Dal admin/service pages
    """
    return url.startswith(ADMIN_PREFIX)


def extract_internal_links(html: str, base_url: str) -> list[str]:
    """
    Extract admin/service internal links from HTML
    """
    soup = BeautifulSoup(html, "html.parser")
    links = set()

    for a in soup.find_all("a", href=True):
        full_url = urljoin(base_url, a["href"])
        if full_url.startswith(ADMIN_PREFIX):
            parsed = urlparse(full_url)
            clean_url = parsed.scheme + "://" + parsed.netloc + parsed.path
            links.add(clean_url)

    return list(links)
# --------------------------------------- #

# ---------- MAIN ------------------------ #
def main():
    seed_urls = fetch_admin_urls_from_sitemap()
    scraped_pages = crawl_admin_pages(seed_urls)

    output = {
        "category": "Administrative and Service Pages",
        "scraped_at": datetime.now().isoformat(),
        "total_pages": len(scraped_pages),
        "pages": scraped_pages
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)

    print(f"\nScraping completed. Data saved to:\n{OUTPUT_FILE}")


    


if __name__ == "__main__":
    main()
 