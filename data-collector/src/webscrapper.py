import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from config import (
    CONTACTS_MAX,
    CONTENT_FOR_MATCHING_MAX_LENGTH,
    LINKS_MAX,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    SUMMARY_MAX_LENGTH,
    USER_AGENT,
)

# Headings that are site nav, not page content. Excluded from headings and content_for_matching.
NAV_HEADINGS = {"Go to", "Info for", "Login", "In this section >", "Find information for...", "More to explore"}

# If summary starts with this, treat as generic tagline and don't use it in content_for_matching.
GENERIC_SUMMARY_PREFIX = "Join 21,000 students"


def webscrapper(urls):
    results = []
    for url in urls:
        try:
            response = requests.get(
                url,
                timeout=REQUEST_TIMEOUT_SECONDS,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            title = soup.title.string.strip() if soup.title and soup.title.string else "(no title)"
            h1_tag = soup.find("h1")
            h1 = h1_tag.get_text(strip=True) if h1_tag else ""

            first_p = soup.find("p")
            summary = first_p.get_text(strip=True)[:SUMMARY_MAX_LENGTH] if first_p else ""
            if first_p and len(first_p.get_text(strip=True)) > SUMMARY_MAX_LENGTH:
                summary += "..."

            headings = [tag.get_text(strip=True) for tag in soup.find_all(["h2", "h3"]) if tag.get_text(strip=True)]
            content_headings = [h for h in headings if h not in NAV_HEADINGS]

            page_path = urlparse(url).path.strip("/")
            page_section = page_path.split("/")[0] if page_path else ""

            links = []
            for a in soup.find_all("a", href=True):
                if len(links) >= LINKS_MAX:
                    break
                href = a.get("href", "").strip()
                if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
                    continue
                full_url = urljoin(url, href)
                link_path = urlparse(full_url).path.strip("/")
                link_section = link_path.split("/")[0] if link_path else ""
                if page_section and link_section != page_section:
                    continue
                links.append({"url": full_url, "text": (a.get_text() or "").strip() or full_url})

            page_text = soup.get_text(separator=" ", strip=True)
            emails = list(set(re.findall(r"\S+@\S+\.\S+", page_text)))
            phones = list(set(re.findall(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", page_text)))
            contacts = (emails + phones)[:CONTACTS_MAX]

            # Single string for retrieval: title + h1 + content headings + summary (skip generic tagline)
            summary_for_matching = "" if summary.startswith(GENERIC_SUMMARY_PREFIX) else summary
            content_for_matching = " ".join(filter(None, [title, h1] + content_headings + [summary_for_matching]))
            if len(content_for_matching) > CONTENT_FOR_MATCHING_MAX_LENGTH:
                content_for_matching = content_for_matching[:CONTENT_FOR_MATCHING_MAX_LENGTH].rsplit(" ", 1)[0] + "..."

            results.append({
                "url": url,
                "title": title,
                "h1": h1,
                "summary": summary,
                "headings": content_headings,
                "content_for_matching": content_for_matching,
                "links": links,
                "contacts": contacts,
            })
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
        time.sleep(REQUEST_DELAY_SECONDS)
    return results
