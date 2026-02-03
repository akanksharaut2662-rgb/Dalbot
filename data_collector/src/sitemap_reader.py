import requests
from bs4 import BeautifulSoup
import warnings
from bs4 import XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

def read_sitemap(url):
    """
    Fetches and parses the sitemap XML, returning a list of URLs.
    """
    try:
        response = requests.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'lxml')
        urls = [loc.text for loc in soup.find_all('loc')]
        return urls
    except Exception as e:
        print(f"Error reading sitemap: {e}")
        return []

def filter_admin_service_urls(urls):
    """
    Filters URLs to include only those related to administrative/service pages.
    Keywords: hr, printing, safety, facilities, financial, housing, research
    """
    keywords = ['hr', 'printing', 'safety', 'facilities', 'financial', 'housing', 'research']
    filtered = []
    for url in urls:
        if any(keyword in url.lower() for keyword in keywords):
            filtered.append(url)
    return filtered

if __name__ == "__main__":
    sitemap_url = "https://www.dal.ca/sitemap.xml"
    urls = read_sitemap(sitemap_url)
    admin_urls = filter_admin_service_urls(urls)
    print(f"Found {len(admin_urls)} administrative/service URLs:")
    for url in admin_urls:
        print(url)