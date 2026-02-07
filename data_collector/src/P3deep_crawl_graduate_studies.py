import json
import os
from urllib.parse import urljoin, urlparse


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_FILE = os.path.join(BASE_DIR, "output", "graduate_pages_content.json")
OUTPUT_LINKS_FILE = os.path.join(BASE_DIR, "output", "graduate_internal_links_unique.json")
OUTPUT_GRAPH_FILE = os.path.join(BASE_DIR, "output", "graduate_link_graph.json")

DOMAIN = "www.dal.ca"


def load_scraped_pages():
    """
    Loads the JSON generated in graduate pages content file.
    This contains page content along with extracted outgoing links.
    """
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_url(base_url, link):
    """
    Converts relative links to absolute URLs and removes fragments (#).
    This prevents duplicate URLs that look different but point to the same page.
    """
    absolute = urljoin(base_url, link)
    parsed = urlparse(absolute)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def extract_internal_links(pages):
    """
    Extracts only internal dal.ca links and builds:
    1) a unique set of URLs
    2) a link graph showing page-to-page navigation
    """
    unique_links = set()
    link_graph = {}

    for page in pages:
        source_url = page["url"]
        link_graph[source_url] = []

        for link in page.get("links", []):
            clean_link = normalize_url(source_url, link)
            parsed = urlparse(clean_link)

            if parsed.netloc == DOMAIN:
                unique_links.add(clean_link)
                link_graph[source_url].append(clean_link)

    return sorted(unique_links), link_graph


def save_json(data, filepath):
    """
    Saves Python data structures into JSON files for later crawling or storage.
    """
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


if __name__ == "__main__":
    print("Loading scraped pages from graduate pages content")
    pages = load_scraped_pages()

    print("Extracting and deduplicating internal links")
    unique_links, link_graph = extract_internal_links(pages)

    save_json(unique_links, OUTPUT_LINKS_FILE)
    save_json(link_graph, OUTPUT_GRAPH_FILE)

    print(f"Unique internal links saved: {len(unique_links)}")
    print("Link graph saved successfully")
