import json
import os
import sys
from datetime import datetime
import mysql.connector

# ---------------- PATH FIX ---------------- #
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../"))
DB_PATH = os.path.join(BASE_DIR, "data_collector", "src", "db")
sys.path.append(DB_PATH)

from db_connection import get_connection

# ---------------- FILE PATHS ---------------- #
PROGRAM_JSON = os.path.join(BASE_DIR, "output", "program_pages_content.json")
ADMIN_JSON = os.path.join(BASE_DIR, "output", "admin_service_pages_content.json")

# ---------------- LOAD JSON ---------------- #
def load_json(path):
    print(f"📥 Loading JSON: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ---------------- INSERT / UPDATE ---------------- #

def upsert_website_page(cursor, page):
    sql = """
    INSERT INTO WEBSITE_PAGE
    (url, page_title, h1, summary, category, last_scraped, headings)
    VALUES (%s,%s,%s,%s,%s,%s,%s)
    ON DUPLICATE KEY UPDATE
        page_title = VALUES(page_title),
        h1 = VALUES(h1),
        summary = VALUES(summary),
        category = VALUES(category),
        last_scraped = VALUES(last_scraped),
        headings = VALUES(headings)
    """

    h1 = page["headings"][0] if page.get("headings") else None

    cursor.execute(sql, (
        page.get("url"),
        page.get("title"),
        h1,
        page.get("content"),
        page.get("page_type"),
        datetime.now(),
        json.dumps(page.get("headings", []))
    ))

    # get page_id (existing or new)
    cursor.execute("SELECT page_id FROM WEBSITE_PAGE WHERE url = %s", (page.get("url"),))
    return cursor.fetchone()[0]


def upsert_scraped_content(cursor, page_id, page):
    sql = """
    INSERT INTO SCRAPED_CONTENT (page_id, raw_text, cleaned_text)
    VALUES (%s,%s,%s)
    ON DUPLICATE KEY UPDATE
        raw_text = VALUES(raw_text),
        cleaned_text = VALUES(cleaned_text)
    """
    cursor.execute(sql, (
        page_id,
        page.get("content"),
        page.get("content")
    ))


def refresh_links(cursor, page_id, links):
    # remove old links
    cursor.execute("DELETE FROM PAGE_LINK WHERE page_id = %s", (page_id,))

    sql = """
    INSERT INTO PAGE_LINK (page_id, link_url, link_text)
    VALUES (%s,%s,%s)
    """
    for link in links:
        cursor.execute(sql, (page_id, link, None))


# ---------------- PROCESSOR ---------------- #

def process_pages(cursor, pages):
    for page in pages:
        page_id = upsert_website_page(cursor, page)
        upsert_scraped_content(cursor, page_id, page)
        refresh_links(cursor, page_id, page.get("links", []))


# ---------------- MAIN ---------------- #

def main():
    print("🚀 Starting JSON → DB ingestion (dedup enabled)")

    conn = get_connection()
    cursor = conn.cursor()

    # Program pages
    if os.path.exists(PROGRAM_JSON):
        program_data = load_json(PROGRAM_JSON)
        print("🗄️ Syncing Program Pages...")
        process_pages(cursor, program_data["pages"])

    # Admin pages
    if os.path.exists(ADMIN_JSON):
        admin_data = load_json(ADMIN_JSON)
        print("🗄️ Syncing Admin/Service Pages...")
        process_pages(cursor, admin_data["pages"])

    conn.commit()
    cursor.close()
    conn.close()

    print("✅ Sync complete (no duplicates, safe re-runs)")


if __name__ == "__main__":
    main()
