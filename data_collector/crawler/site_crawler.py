"""Dalhousie scraper for pages and file links."""

import json
import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Set
from typing import Tuple

# ============ CONFIGURATION ============

BASE_DIR = Path(__file__).resolve().parents[1]  
OUTPUT_DIR = BASE_DIR / "output"
PAGES_OUTPUT_DIR = OUTPUT_DIR / "pages"
FILES_OUTPUT_DIR = OUTPUT_DIR / "files"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PAGES_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FILES_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Dalhousie-Academic-Chatbot/1.0"
}

SITEMAP_URL = "https://www.dal.ca/sitemap.xml"
REQUEST_DELAY = 0.5
REQUEST_TIMEOUT = 15

# Scope definitions
SCOPE_PREFIXES = {
    "graduate": "https://www.dal.ca/academics/programs/graduate",
    "programs": "https://www.dal.ca/academics/programs/",
    "admin": "https://www.dal.ca/dept/",
    "admissions": "https://www.dal.ca/admissions/",
    "study": "https://www.dal.ca/study/program-sites",
    "campus": "https://www.dal.ca/campus"
}

# Crawling limits
DEFAULT_MAX_DEPTH = 5
DEFAULT_MAX_PAGES = 1000

# Elements to exclude
EXCLUDE_ELEMENTS = ["nav", "footer", "script", "style", "aside"]

# File extensions to detect
FILE_EXTENSIONS = [".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx"]

# ============ HELPERS ============

def load_existing_data(output_path: Path) -> Dict:
    if output_path.exists():
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[INFO] Could not load existing data: {e}")
            return None
    return None

def create_page_hash(page_data: Dict) -> str:
    content = page_data.get("title", "") + "|".join(page_data.get("main_content", []))
    return str(hash(content))

def merge_scraped_data(existing_pages: List[Dict], new_pages: List[Dict]) -> List[Dict]:
    existing_dict = {page["url"]: page for page in existing_pages}
    updated_count = 0
    new_count = 0
    unchanged_count = 0

    for new_page in new_pages:
        url = new_page["url"]
        if url in existing_dict:
            old_hash = create_page_hash(existing_dict[url])
            new_hash = create_page_hash(new_page)
            if old_hash != new_hash:
                existing_dict[url] = new_page
                updated_count += 1
                print(f"[UPDATE] Content changed: {url}")
            else:
                unchanged_count += 1
        else:
            existing_dict[url] = new_page
            new_count += 1
            print(f"[NEW] New page found: {url}")

    print(f"\n[MERGE] Summary: {new_count} new, {updated_count} updated, {unchanged_count} unchanged")
    return list(existing_dict.values())

def fetch_seed_urls_from_sitemap(scope: str) -> List[str]:
    print(f"[P1] Fetching sitemap for scope: {scope}")
    try:
        response = requests.get(SITEMAP_URL, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "xml")
        all_urls = [loc.text.strip() for loc in soup.find_all("loc")]
        prefix = SCOPE_PREFIXES.get(scope)
        if not prefix:
            raise ValueError(f"Unknown scope: {scope}")
        seed_urls = [url for url in all_urls if url.startswith(prefix.rstrip())]
        print(f"[P1] Found {len(seed_urls)} seed URLs for scope '{scope}'")
        return list(set(seed_urls))
    except Exception as e:
        print(f"[P1] Error fetching sitemap: {e}")
        return []

def scrape_page(url: str) -> Optional[Dict]:
    try:
        response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(EXCLUDE_ELEMENTS):
            tag.decompose()
        title = soup.title.get_text(strip=True) if soup.title else ""
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1","h2","h3"])]
        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
        links = [a["href"] for a in soup.find_all("a", href=True) if a["href"].startswith("http")]
        return {"url": url, "title": title, "headings": headings, "main_content": paragraphs, "links": links}
    except Exception as e:
        print(f"[P2] Error scraping {url}: {e}")
        return None

def scrape_initial_pages(seed_urls: List[str]) -> List[Dict]:
    print(f"[P2] Scraping {len(seed_urls)} initial pages")
    scraped_pages = []
    for idx, url in enumerate(seed_urls, 1):
        print(f"[P2] [{idx}/{len(seed_urls)}] Scraping: {url}")
        page_data = scrape_page(url)
        if page_data:
            scraped_pages.append(page_data)
        time.sleep(REQUEST_DELAY)
    print(f"[P2] Scraped {len(scraped_pages)} pages successfully")
    return scraped_pages

def normalize_url(base_url: str, link: str) -> str:
    absolute = urljoin(base_url, link)
    parsed = urlparse(absolute)
    path = parsed.path.rstrip('/')
    return f"{parsed.scheme}://{parsed.netloc}{path}"

def extract_internal_links(pages: List[Dict], scope: str) -> Set[str]:
    print(f"[P3] Extracting all internal links")
    unique_links = set()
    total_links = 0
    for page in pages:
        source_url = page["url"]
        page_links = page.get("links", [])
        total_links += len(page_links)
        for link in page_links:
            clean_link = normalize_url(source_url, link)
            unique_links.add(clean_link)
    print(f"[P3] Total links found: {total_links}, Unique: {len(unique_links)}")
    return unique_links

def get_already_scraped_urls(scraped_pages: List[Dict]) -> Set[str]:
    return {page["url"] for page in scraped_pages}

def deep_crawl_new_links(
    internal_links: Set[str],
    already_scraped_urls: Set[str],
    max_pages: int = DEFAULT_MAX_PAGES,
) -> List[Dict]:
    print(f"[P4] Starting deep crawl...")
    urls_to_scrape = [url for url in internal_links if url not in already_scraped_urls][:max_pages]
    print(f"[P4] New pages to scrape: {len(urls_to_scrape)}")
    new_pages = []
    for idx, url in enumerate(urls_to_scrape, 1):
        print(f"[P4] [{idx}/{len(urls_to_scrape)}] Scraping: {url}")
        page_data = scrape_page(url)
        if page_data:
            new_pages.append(page_data)
        time.sleep(REQUEST_DELAY)
    print(f"[P4] Deep crawl completed: {len(new_pages)} new pages")
    return new_pages

# ============ FILE LINKS ============

def is_file_link(url: str) -> bool:
    return any(url.lower().endswith(ext) for ext in FILE_EXTENSIONS)

def extract_file_links(pages: List[Dict]) -> List[Dict]:
    file_links = {}
    for page in pages:
        source = page["url"]
        for link in page.get("links", []):
            if is_file_link(link):
                if link not in file_links:
                    file_links[link] = {
                        "file_url": link,
                        "source_page": source,
                        "file_type": os.path.splitext(link)[1].lower(),
                        "discovered_at": datetime.now().isoformat()
                    }
    return list(file_links.values())

# ============ MAIN SCRAPER CLASS ============

class UnifiedDalScraper:
    def __init__(self, scope: str, max_pages: int = DEFAULT_MAX_PAGES, incremental: bool = True):
        self.scope = scope
        self.max_pages = max_pages
        self.incremental = incremental

    def execute(self) -> Tuple[List[Dict], List[Dict]]:
        seed_urls = self._get_seed_urls()
        initial_pages = self._scrape_initial(seed_urls)

        internal_links = self._extract_links(initial_pages)
        already_scraped = self._get_scraped_urls(initial_pages)

        remaining = self.max_pages - len(initial_pages)
        new_pages = self._deep_crawl(internal_links, already_scraped, remaining)

        all_pages = initial_pages + new_pages
        file_links = self._extract_files(all_pages)

        return all_pages, file_links

    def _get_seed_urls(self) -> List[str]:
        return fetch_seed_urls_from_sitemap(self.scope)

    def _scrape_initial(self, seed_urls: List[str]) -> List[Dict]:
        return scrape_initial_pages(seed_urls)

    def _extract_links(self, pages: List[Dict]) -> Set[str]:
        return extract_internal_links(pages, self.scope)

    def _get_scraped_urls(self, pages: List[Dict]) -> Set[str]:
        return get_already_scraped_urls(pages)

    def _deep_crawl(self, links: Set[str], scraped: Set[str], remaining: int) -> List[Dict]:
        return deep_crawl_new_links(links, scraped, remaining)

    def _extract_files(self, pages: List[Dict]) -> List[Dict]:
        return extract_file_links(pages)


    def _resolve_page_output(self, output_filename: Optional[str]) -> Path:
        if output_filename:
            return PAGES_OUTPUT_DIR / output_filename
        return PAGES_OUTPUT_DIR / f"{self.scope}_pages.json"

    def _build_final_pages(self, pages_output_path: Path, new_scraped_pages: List[Dict]) -> List[Dict]:
        if not self.incremental:
            return new_scraped_pages

        existing_pages = self._load_existing_pages(pages_output_path)
        if not existing_pages:
            return new_scraped_pages

        return self._merge_pages(existing_pages, new_scraped_pages)

    def _load_existing_pages(self, path: Path) -> List[Dict]:
        data = load_existing_data(path)
        return data.get("pages", []) if data else []

    def _merge_pages(self, existing: List[Dict], new: List[Dict]) -> List[Dict]:
        return merge_scraped_data(existing, new)    

    def _write_pages(self, pages_output_path: Path, final_pages: List[Dict]) -> None:
        payload = {
            "scope": self.scope,
            "scraped_at": datetime.now().isoformat(),
            "total_pages": len(final_pages),
            "max_pages": self.max_pages,
            "pages": final_pages,
        }
        with open(pages_output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def _load_existing_file_links(self, files_output_path: Path) -> Dict[str, Dict]:
        if not (self.incremental and files_output_path.exists()):
            return {}

        try:
            with open(files_output_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {item["file_url"]: item for item in data.get("files", [])}
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[INFO] Could not load existing file links: {exc}")
            return {}

    def _merge_file_links(self, existing_files: Dict[str, Dict], file_links: List[Dict]) -> Dict[str, Dict]:
        for item in file_links:
            if item["file_url"] not in existing_files:
                existing_files[item["file_url"]] = item
        return existing_files

    def _write_file_links(self, files_output_path: Path, merged_files: Dict[str, Dict]) -> None:
        payload = {
            "scraped_at": datetime.now().isoformat(),
            "total_files": len(merged_files),
            "files": list(merged_files.values()),
        }
        with open(files_output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def save_results(self, output_filename: Optional[str] = None) -> str:
        pages_output_path = self._resolve_page_output(output_filename)
        files_output_path = FILES_OUTPUT_DIR / f"{self.scope}_file_links.json"
        new_scraped_pages, file_links = self.execute()
        final_pages = self._build_final_pages(pages_output_path, new_scraped_pages)
        self._write_pages(pages_output_path, final_pages)
        print(f"✓ Pages saved to: {pages_output_path}")

        existing_files = self._load_existing_file_links(files_output_path)
        merged_files = self._merge_file_links(existing_files, file_links)
        self._write_file_links(files_output_path, merged_files)
        print(f"✓ File links saved to: {files_output_path}")

        return str(pages_output_path)

# ============ CONVENIENCE FUNCTIONS ============

def scrape_scope(scope: str, max_pages: int = DEFAULT_MAX_PAGES, incremental: bool = True) -> str:
    scraper = UnifiedDalScraper(scope=scope, max_pages=max_pages, incremental=incremental)
    return scraper.save_results()

def scrape_all_scopes(max_pages_per_scope: int = DEFAULT_MAX_PAGES, incremental: bool = True) -> Dict[str, str]:
    results = {}
    for scope in SCOPE_PREFIXES.keys():
        print(f"\n{'='*60}")
        print(f"Starting scrape for scope: {scope.upper()}")
        print(f"{'='*60}\n")
        output_path = scrape_scope(scope=scope, max_pages=max_pages_per_scope, incremental=incremental)
        results[scope] = output_path
    return results

# ============ MAIN ============

if __name__ == "__main__":
    import argparse

    scope_arg_options = {
        "type": str,
        "required": False,
        "default": "all",
        "choices": list(SCOPE_PREFIXES.keys()) + ["all"],
        "help": "Scope to scrape (default: all)",
    }
    max_pages_arg_options = {
        "type": int,
        "default": DEFAULT_MAX_PAGES,
        "help": "Maximum number of pages to scrape",
    }
    full_arg_options = {
        "action": "store_true",
        "default": False,
        "help": "Force full scrape (disable incremental updates)",
    }

    parser = argparse.ArgumentParser(
        description="Unified Dalhousie Web Scraper (Pages + File Links)"
    )
    parser.add_argument("--scope", **scope_arg_options)
    parser.add_argument("--max-pages", **max_pages_arg_options)
    parser.add_argument("--full", **full_arg_options)
    args = parser.parse_args()

    incremental = not args.full

    if args.scope == "all":
        print("Scraping all scopes")
        results = scrape_all_scopes(max_pages_per_scope=args.max_pages, incremental=incremental)
        print("\n" + "="*60)
        print("ALL SCOPES COMPLETED")
        print("="*60)
        for scope, path in results.items():
            print(f"{scope}: {path}")
    else:
        scrape_scope(scope=args.scope, max_pages=args.max_pages, incremental=incremental)
