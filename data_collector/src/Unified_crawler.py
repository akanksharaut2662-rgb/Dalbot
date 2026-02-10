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
    "programs": "https://www.dal.ca/academics/programs/ ",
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
        
        seed_urls = [url for url in all_urls if url.startswith(prefix)]
        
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
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def extract_internal_links(pages: List[Dict], scope: str) -> Set[str]:
    """
    P3: Extract unique internal links from scraped pages.
    """
    print(f"[P3] Extracting internal links")
    
    unique_links = set()
    prefix = SCOPE_PREFIXES.get(scope)
    
    for page in pages:
        source_url = page["url"]
        
        for link in page.get("links", []):
            clean_link = normalize_url(source_url, link)
            parsed = urlparse(clean_link)
            
            # Only keep links within scope
            if parsed.netloc == "www.dal.ca" and clean_link.startswith(prefix):
                unique_links.add(clean_link)
    
    print(f"[P3] Found {len(unique_links)} unique internal links")
    return unique_links

# ============ P4: DEEP CRAWL NEW LINKS ============

def get_already_scraped_urls(scraped_pages: List[Dict]) -> Set[str]:
    """
    P4: Get set of already scraped URLs to avoid duplicates.
    From your deep_crawler.py (P4)
    """
    return {page["url"] for page in scraped_pages}


def deep_crawl_new_links(
    internal_links: Set[str],
    already_scraped_urls: Set[str],
    max_pages: int = DEFAULT_MAX_PAGES
) -> List[Dict]:
    """
    P4: Scrape newly discovered internal links.
    Equivalent to your deep_crawler.py (P4)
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
