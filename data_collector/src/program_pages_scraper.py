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
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "program_pages_content.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------------- CONFIG ---------------- #
HEADERS = {
    "User-Agent": "Dalhousie-Academic-Chatbot/1.0 (Educational Project)"
}

SITEMAP_URL = "https://www.dal.ca/sitemap.xml"
PROGRAM_PREFIX = "https://www.dal.ca/academics/programs/"

MAX_DEPTH = 15          # deep recursion safety cap
MAX_PAGES = 5000        # crawl until exhaustion
REQUEST_DELAY = 0.4
# -------------------------------------- #

# ---------- FETCH PROGRAM SEED URLS ------- #
def fetch_program_urls_from_sitemap():
    print("Fetching sitemap...")

    response = requests.get(SITEMAP_URL, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "xml")
    urls = [loc.text.strip() for loc in soup.find_all("loc")]

    # Only program pages as seeds
    program_urls = [
        url for url in urls
        if url.startswith(PROGRAM_PREFIX)
    ]

    print(f"Program seed URLs found: {len(program_urls)}")
    return list(set(program_urls))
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

        # -------- internal program links -------- #
        links = set()
        for a in soup.find_all("a", href=True):
            full_url = urljoin(url, a["href"])
            parsed = urlparse(full_url)
            clean_url = parsed.scheme + "://" + parsed.netloc + parsed.path

            if clean_url.startswith(PROGRAM_PREFIX):
                links.add(clean_url)

        return {
            "url": url,
            "title": title,
            "headings": headings,
            "content": " ".join(paragraphs),
            "links": list(links)
        }

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None
# --------------------------------------- #

# ---------- TRUE RECURSIVE CRAWLER ------------ #
def crawl_program_pages(seed_urls):
    visited = set()
    queue = deque([(url, 0) for url in seed_urls])
    results = []

    while queue:
        current_url, depth = queue.popleft()

        if current_url in visited:
            continue
        if depth > MAX_DEPTH:
            continue
        if len(results) >= MAX_PAGES:
            break

        visited.add(current_url)
        print(f"[RECURSIVE] Depth {depth}: {current_url}")

        page_data = scrape_page(current_url)

        if page_data:
            page_data["depth"] = depth
            page_data["page_type"] = "Individual Program Recursive Page"
            results.append(page_data)

            # enqueue ALL inner links
            for link in page_data["links"]:
                if link not in visited:
                    queue.append((link, depth + 1))

        time.sleep(REQUEST_DELAY)

    return results
# --------------------------------------- #

# ---------- MAIN ------------------------ #
def main():
    seed_urls = fetch_program_urls_from_sitemap()
    scraped_pages = crawl_program_pages(seed_urls)

    output = {
        "category": "Individual Program Pages (Recursive)",
        "scraped_at": datetime.now().isoformat(),
        "total_pages": len(scraped_pages),
        "pages": scraped_pages
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)

    print("\nScraping completed successfully.")
    print(f"Total pages scraped: {len(scraped_pages)}")
    print(f"Data saved to:\n{OUTPUT_FILE}")


if __name__ == "__main__":
    main()
