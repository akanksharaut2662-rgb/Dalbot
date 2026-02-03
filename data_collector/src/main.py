import requests
from bs4 import BeautifulSoup
import mysql.connector
from sitemap_reader import read_sitemap, filter_admin_service_urls

def scrape_page(url):
    """
    Scrapes a single page and extracts key information.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # Extract basic info
        title = soup.title.text.strip() if soup.title else 'No title'
        h1 = soup.find('h1').text.strip() if soup.find('h1') else 'No H1'
        paragraphs = [p.text.strip() for p in soup.find_all('p') if p.text.strip()]
        content = ' '.join(paragraphs[:5])  # First 5 paragraphs

        return {
            'url': url,
            'title': title,
            'h1': h1,
            'content': content
        }
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None

def save_to_database(data_list, host='csci5308-vm4.research.cs.dal.ca', database='CSCI5308_4_DEVINT', user='CSCI5308_4_DEVINT_USER', password='HeeNgahX5o'):
    """
    Saves scraped data to MySQL database using WEBSITE_PAGE and SCRAPED_CONTENT tables.
    """
    from datetime import date
    conn = None
    try:
        conn = mysql.connector.connect(
            host=host,
            database=database,
            user=user,
            password=password
        )
        cursor = conn.cursor()
        category = 'Administrative/Service'
        last_scraped = date.today()
        for data in data_list:
            if data:
                # Insert or update WEBSITE_PAGE
                cursor.execute('''
                    INSERT INTO WEBSITE_PAGE (url, page_title, category, last_scraped)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    page_title=VALUES(page_title), last_scraped=VALUES(last_scraped)
                ''', (data['url'], data['title'], category, last_scraped))
                
                # Get the page_id
                cursor.execute('SELECT page_id FROM WEBSITE_PAGE WHERE url = %s', (data['url'],))
                page_id = cursor.fetchone()[0]
                
                # Prepare raw_text: combine h1 and content
                raw_text = f"{data['h1']}\n{data['content']}"
                cleaned_text = raw_text  # For now, same as raw; can add processing later
                
                # Insert into SCRAPED_CONTENT
                cursor.execute('''
                    INSERT INTO SCRAPED_CONTENT (page_id, raw_text, cleaned_text)
                    VALUES (%s, %s, %s)
                ''', (page_id, raw_text, cleaned_text))
        
        conn.commit()
        print(f"Data saved to MySQL database {database} in WEBSITE_PAGE and SCRAPED_CONTENT tables")
    except mysql.connector.Error as e:
        print(f"MySQL error: {e}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

def main():
    print("Data collector starting...")
    sitemap_url = "https://www.dal.ca/sitemap.xml"
    urls = read_sitemap(sitemap_url)
    admin_urls = filter_admin_service_urls(urls)
    print(f"Found {len(admin_urls)} administrative/service URLs.")

    scraped_data = []
    for url in admin_urls[:10]:  # Limit to 10 for testing
        data = scrape_page(url)
        if data:
            scraped_data.append(data)
            print(f"Scraped: {url}")

    # Save to database
    save_to_database(scraped_data)

if __name__ == "__main__":
    main()
