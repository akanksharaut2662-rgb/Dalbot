import requests
from bs4 import BeautifulSoup
import json
import os


SITEMAP_URL = "https://www.dal.ca/sitemap.xml"
TARGET_PREFIX = "https://www.dal.ca/academics/programs/graduate"
OUTPUT_DIR = "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def fetch_sitemap_urls():
    print("Fetching sitemap")
    response = requests.get(SITEMAP_URL, timeout=15)
    response.raise_for_status()

    soup = BeautifulSoup(response.content, "xml")

    urls = []
    for loc in soup.find_all("loc"):
        urls.append(loc.text.strip())

    print(f"Total URLs found in the sitemap: {len(urls)}")
    return urls

def filter_graduate_urls(urls):
    graduate_urls = []

    for url in urls:
        if url.startswith(TARGET_PREFIX):
            graduate_urls.append(url)

    print(f"Graduate program URLs found: {len(graduate_urls)}")
    return graduate_urls

def save_urls_to_json(urls, filename):
    path = os.path.join(OUTPUT_DIR, filename)  

    with open(path, "w", encoding="utf-8") as f:
        json.dump(urls,f,indent=2)

    print(f"Saved {len(urls)} URLs to {path}")



if __name__ == "__main__":
    all_urls = fetch_sitemap_urls()
    graduate_urls = filter_graduate_urls(all_urls)
    save_urls_to_json(graduate_urls, "graduate_program_urls.json")

