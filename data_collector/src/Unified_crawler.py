"""
Unified Web Scraper for Dalhousie University Website to support all the team member's logic.

Structure:
- Fetch seed URLs from sitemap (P1)
- Scrape initial pages (P2)
- Extract internal links (P3)
- Deep crawl discovered links (P4)
- Output: Single consolidated JSON per scope
"""

import json
import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Set


# ============ CONFIGURATION ============

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Dalhousie-Academic-Chatbot/1.0"
}

SITEMAP_URL = "https://www.dal.ca/sitemap.xml"
REQUEST_DELAY = 0.5
REQUEST_TIMEOUT = 15

# Scope definitions - 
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
SAMPLE_LINK_PREVIEW_LIMIT = 15

# Elements to exclude
EXCLUDE_ELEMENTS = ["nav", "footer", "script", "style", "aside"]

# ============ INCREMENTAL UPDATE HELPERS ============

def load_existing_data(output_path: Path) -> Dict:
    """
    Load existing scraped data if it exists.
    """
    if output_path.exists():
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[INFO] Could not load existing data: {e}")
            return None
    return None

def create_page_hash(page_data: Dict) -> str:
    """
    Create a hash of page content to detect changes.
    Simple approach: combine title + main_content
    """
    content = page_data.get("title", "") + "|".join(page_data.get("main_content", []))
    return str(hash(content))

def merge_scraped_data(existing_pages: List[Dict], new_pages: List[Dict]) -> List[Dict]:
    """
    Merge new scraped pages with existing ones.
    Only update if content has changed.
    """
    # Create a dictionary of existing pages by URL
    existing_dict = {page["url"]: page for page in existing_pages}
    
    updated_count = 0
    new_count = 0
    unchanged_count = 0
    
    for new_page in new_pages:
        url = new_page["url"]
        
        if url in existing_dict:
            # Check if content changed
            old_hash = create_page_hash(existing_dict[url])
            new_hash = create_page_hash(new_page)
            
            if old_hash != new_hash:
                # Content changed - update it
                existing_dict[url] = new_page
                updated_count += 1
                print(f"[UPDATE] Content changed: {url}")
            else:
                unchanged_count += 1
        else:
            # New page
            existing_dict[url] = new_page
            new_count += 1
            print(f"[NEW] New page found: {url}")
    
    print(f"\n[MERGE] Summary: {new_count} new, {updated_count} updated, {unchanged_count} unchanged")
    
    return list(existing_dict.values())


# ============ P1: FETCH SEED URLs FROM SITEMAP ============

def fetch_seed_urls_from_sitemap(scope: str) -> List[str]:
    """
    P1: Fetch URLs from sitemap filtered by scope prefix.
    """
    print(f"[P1] Fetching sitemap for scope: {scope}")
    
    try:
        response = requests.get(SITEMAP_URL, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, "xml")
        all_urls = [loc.text.strip() for loc in soup.find_all("loc")]
        
        # Filter by scope prefix
        prefix = SCOPE_PREFIXES.get(scope)
        if not prefix:
            raise ValueError(f"Unknown scope: {scope}")
        
        seed_urls = [url for url in all_urls if url.startswith(prefix.rstrip())]
        
        print(f"[P1] Found {len(seed_urls)} seed URLs for scope '{scope}'")
        return list(set(seed_urls))
        
    except Exception as e:
        print(f"[P1] Error fetching sitemap: {e}")
        return []


# ============ P2: SCRAPE INITIAL PAGES ============

def scrape_page(url: str) -> Optional[Dict]:
    """
    P2: Scrape a single page and extract content.
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Remove unwanted elements
        for tag in soup(EXCLUDE_ELEMENTS):
            tag.decompose()
        
        # Extract title
        title = soup.title.get_text(strip=True) if soup.title else ""
        
        # Extract headings
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])]
        
        # Extract paragraphs
        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
        
        # Extract links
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
        
    except Exception as e:
        print(f"[P2] Error scraping {url}: {e}")
        return None


def scrape_initial_pages(seed_urls: List[str]) -> List[Dict]:
    """
    P2: Scrape all seed URLs from sitemap.
    """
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

# ============ P3: EXTRACT INTERNAL LINKS ============

def normalize_url(base_url: str, link: str) -> str:
    """
    Normalize URL - convert relative to absolute, remove fragments.
    """
    absolute = urljoin(base_url, link)
    parsed = urlparse(absolute)
    path = parsed.path.rstrip('/')
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def extract_internal_links(pages: List[Dict], scope: str) -> Set[str]:
    """
    P3: Extract ALL unique links from scraped pages.
    Crawls EVERY link found, regardless of domain.
    """
    print(f"[P3] Extracting ALL internal links (no domain restrictions)")
    
    unique_links = set()
    
    # Debug counter
    total_links = 0
    
    for page in pages:
        source_url = page["url"]
        page_links = page.get("links", [])
        total_links += len(page_links)
        
        for link in page_links:
            # Normalize the link (convert relative to absolute)
            clean_link = normalize_url(source_url, link)
            
            # Add ALL links without any domain restriction
            unique_links.add(clean_link)
    
    # Debug output
    print(f"[P3] DEBUG: Total links found: {total_links}")
    print(f"[P3] DEBUG: Unique links after deduplication: {len(unique_links)}")
    
    # Show sample links
    if unique_links:
        print(f"\n[P3] Sample links to be crawled (first {SAMPLE_LINK_PREVIEW_LIMIT}):")
        for link in list(unique_links)[:SAMPLE_LINK_PREVIEW_LIMIT]:
            print(f"     - {link}")
    
    print(f"\n[P3] Found {len(unique_links)} unique links to crawl")
    return unique_links


# ============ P4: DEEP CRAWL NEW LINKS ============

def get_already_scraped_urls(scraped_pages: List[Dict]) -> Set[str]:
    """
    P4: Get set of already scraped URLs to avoid duplicates.
    """
    return {page["url"] for page in scraped_pages}


def deep_crawl_new_links(
    internal_links: Set[str],
    already_scraped_urls: Set[str],
    max_pages: int = DEFAULT_MAX_PAGES
) -> List[Dict]:
    """
    P4: Scrape newly discovered internal links.
    """
    print(f"[P4] Starting deep crawl...")
    
    urls_to_scrape = [url for url in internal_links if url not in already_scraped_urls]
    urls_to_scrape = urls_to_scrape[:max_pages]  # Limit to max_pages
    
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

# ============ MAIN SCRAPER CLASS ============

class UnifiedDalScraper:
    """
    Unified scraper for entire pipeline logic.
    """
    
    def __init__(
        self,
        scope: str,
        max_pages: int = DEFAULT_MAX_PAGES,
        incremental: bool = True
    ):
        self.scope = scope
        self.max_pages = max_pages
        self.incremental = incremental


    def execute(self) -> List[Dict]:
        """
        Execute the scraping pipeline
        """
        
        seed_urls = fetch_seed_urls_from_sitemap(self.scope)
            
        # P2: Scrape initial pages
        initial_pages = scrape_initial_pages(seed_urls)
            
        # P3: Extract internal links
        internal_links = extract_internal_links(initial_pages, self.scope)
            
        # P4: Deep crawl new links
        already_scraped = get_already_scraped_urls(initial_pages)
        new_pages = deep_crawl_new_links(
                internal_links,
                already_scraped,
                self.max_pages - len(initial_pages)
            )
            
        # Combine all pages
        all_pages = initial_pages + new_pages
        return all_pages

    
    def save_results(self, output_filename: Optional[str] = None) -> str:

        # Prepare output
        if not output_filename:
            output_filename = f"{self.scope}_pages_content.json"
        
        output_path = OUTPUT_DIR / output_filename
        
        # Load existing data if incremental mode is enabled
        existing_data = None
        if self.incremental:
            existing_data = load_existing_data(output_path)
        
        # Execute scraping 
        new_scraped_pages = self.execute()
        
        # Merge with existing data if available
        if existing_data and self.incremental:
            print(f"\n[INCREMENTAL] Merging with existing data...")
            existing_pages = existing_data.get("pages", [])
            final_pages = merge_scraped_data(existing_pages, new_scraped_pages)
        else:
            print(f"\n[FULL SCRAPE] Creating new dataset...")
            final_pages = new_scraped_pages
        
        # Single consolidated JSON
        output_data = {
            "scope": self.scope,
            "scraped_at": datetime.now().isoformat(),
            "total_pages": len(final_pages),  # Fixed: use final_pages
            "max_pages": self.max_pages,
            "pages": final_pages  # Fixed: use final_pages
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Saved {len(final_pages)} pages to: {output_path}")
        return str(output_path)



# ============ CONVENIENCE FUNCTIONS ============

def scrape_scope(
    scope: str,
    max_pages: int = DEFAULT_MAX_PAGES,
    incremental: bool = True
) -> str:
    """
    Scrape a specific scope using P1-P4 pipeline.
    
    Args:
        scope: One of 'graduate', 'programs', 'admin', 'admissions', 'study', 'campus'
        max_pages: Maximum number of pages to scrape
    Returns:
        Path to output JSON file
    """
    scraper = UnifiedDalScraper(
        scope=scope,
        max_pages=max_pages,
        incremental= incremental
    )
    
    return scraper.save_results()


def scrape_all_scopes(
    max_pages_per_scope: int = DEFAULT_MAX_PAGES,
    incremental: bool = True
) -> Dict[str, str]:
    
    """
    Scrape all defined scopes.
    
    Returns:
        Dictionary mapping scope names to output file paths
    """
    results = {}
    
    for scope in SCOPE_PREFIXES.keys():
        print(f"\n{'='*60}")
        print(f"Starting scrape for scope: {scope.upper()}")
        print(f"{'='*60}\n")
        
        output_path = scrape_scope(
            scope=scope,
            max_pages=max_pages_per_scope,
            incremental= incremental
        )
        
        results[scope] = output_path
    
    return results


# ============ MAIN ============

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Unified Dalhousie Web Scraper (P1-P4 Pipeline)")
    parser.add_argument(
        "--scope",
        type=str,
        required=False,  
        default="all",   # Added default value
        choices=list(SCOPE_PREFIXES.keys()) + ["all"],
        help="Scope to scrape (default: all)"
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help="Maximum number of pages to scrape"
    )
    
    parser.add_argument(
    "--full",
    action="store_true",
    default=False, 
    help="Force full scrape (disable incremental updates)"
    )

    args = parser.parse_args()

    incremental = not args.full 
    
    if args.scope == "all":
        print("Scraping all scopes")
        results = scrape_all_scopes(max_pages_per_scope=args.max_pages, incremental= incremental)
        print("\n" + "="*60)
        print("ALL SCOPES COMPLETED")
        print("="*60)
        for scope, path in results.items():
            print(f"{scope}: {path}")
    else:
        scrape_scope(
            scope=args.scope,
            max_pages=args.max_pages,
            incremental=incremental
        )

