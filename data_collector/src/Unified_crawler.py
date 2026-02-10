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
DEFAULT_MAX_DEPTH = 2
DEFAULT_MAX_PAGES = 300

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
