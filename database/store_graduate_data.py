import mysql.connector
from datetime import datetime
from db_connector import get_connection

DRY_RUN = True #setting up fpr Sprint and Mid-term Demo

def get_or_create_page(cursor, page):
    """
    Inserts a page into WEBSITE_PAGE if it does not exist.
    Returns page_id.
    """

    select_query = """
        SELECT page_id FROM WEBSITE_PAGE WHERE url = %s
    """
    cursor.execute(select_query, (page["url"],))
    result = cursor.fetchone()

    if result:
        return result[0]  # page already exists

    insert_query = """
        INSERT INTO WEBSITE_PAGE
        (url, page_title, h1, summary, category, last_scraped,
         content_for_matching, headings)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """

    # Handle headings - convert list to string if needed
    import json
    headings_value = page.get("headings")
    if isinstance(headings_value, list):
        headings_value = json.dumps(headings_value)
    elif headings_value is None:
        headings_value = None

    main_content = page.get("main_content")
    if isinstance(main_content, list):
        main_content = "\n".join(main_content)    

    cursor.execute(
        insert_query,
        (
            page["url"],
            page.get("title"),
            page.get("title"),  # Use title as h1 if no separate h1 field
            None,  # summary
            None,  # category
            datetime.now(),
            main_content,
            headings_value,
        )
    )

    return cursor.lastrowid


def store_content(cursor, page_id, main_content):
    """
    Store the main content. Handle if it's a list or string.
    """
    # Check if content already exists
    cursor.execute("SELECT page_id FROM SCRAPED_CONTENT WHERE page_id = %s", (page_id,))
    if cursor.fetchone():
        print(f"Content for page_id {page_id} already exists, skipping")
        return
    
    # Convert to string if it's a list
    if isinstance(main_content, list):
        cleaned_text = "\n".join(main_content)
    else:
        cleaned_text = main_content or ""
    
    cursor.execute("""
        INSERT INTO SCRAPED_CONTENT (page_id, cleaned_text)
        VALUES (%s, %s)
    """, (page_id, cleaned_text))


def store_links(cursor, page_id, links):
    """
    Store links. Handle both string URLs and dict objects.
    """
    query = """
        INSERT INTO PAGE_LINK (page_id, link_url, link_text)
        VALUES (%s, %s, %s)
    """

    for link in links:
        # Check if link is a string or dict
        if isinstance(link, str):
            link_url = link
            link_text = None
        else:
            link_url = link.get("url")
            link_text = link.get("text")
        
        cursor.execute(query, (page_id, link_url, link_text))


def store_contacts(cursor, page_id, contacts):
    """
    Store contact information.
    """
    query = """
        INSERT INTO PAGE_CONTACT (page_id, contact_value)
        VALUES (%s, %s)
    """

    for contact in contacts:
        cursor.execute(query, (page_id, contact))


def store_page(page):
    """
    page = {
        "url": "...",
        "title": "...",
        "headings": ["...", "..."] or "...",
        "main_content": ["...", "..."] or "...",
        "links": ["url1", "url2"] or [{"url": "...", "text": "..."}]
    }
    """

    if DRY_RUN:
        print("\n[DRY RUN] Would store page:")
        print(f"URL: {page.get('url')}")
        print(f"Title: {page.get('title')}")
        print(f"Headings count: {len(page.get('headings', []))}")
        print(f"Main content blocks: {len(page.get('main_content', []))}")
        print(f"Links found: {len(page.get('links', []))}")
        return   # EXIT BEFORE DB IS TOUCHED

    conn = get_connection()
    cursor = conn.cursor()

    try:
        page_id = get_or_create_page(cursor, page)
        store_content(cursor, page_id, page.get("main_content", ""))
        store_links(cursor, page_id, page.get("links", []))
        store_contacts(cursor, page_id, page.get("contacts", []))

        conn.commit()
        print(f"Stored page: {page['url']} (page_id={page_id})")

    except Exception as e:
        conn.rollback()
        raise e

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    import os
    import json

    BASE_DIR = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

    OUTPUT_DIR = os.path.join(BASE_DIR, "output")

    INPUT_FILES = [
        os.path.join(OUTPUT_DIR, "graduate_pages_content.json"),
        os.path.join(OUTPUT_DIR, "graduate_pages_content_extended.json")
    ]

    # Sanity check for paths
    print("Project root:", BASE_DIR)
    print("Output directory:", OUTPUT_DIR)

    for path in INPUT_FILES:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing input file: {path}")
        print(f"Found input file: {path}")

    # Load + store data
    total_pages = 0

    for json_path in INPUT_FILES:
        print(f"\nProcessing: {os.path.basename(json_path)}")

        with open(json_path, "r", encoding="utf-8") as f:
            pages = json.load(f)

        print(f"Pages loaded: {len(pages)}")

        for page in pages[:3]:
            print(f"JSON keys: {page.keys()}")
            store_page(page)  
            total_pages += 1

    print("\n===================================")
    print(f"DB ingestion complete")
    print(f"Total pages stored: {total_pages}")
    print("===================================")
