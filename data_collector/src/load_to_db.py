"""
Load scraped_pages.json into MySQL (WEBSITE_PAGE, SCRAPED_CONTENT, PAGE_LINK, PAGE_CONTACT).
Uses the same .env credentials as check_connection.py.

Run from data-collector:  python -m src.load_to_db
Or from data-collector/src:  python load_to_db.py

Env vars (see data-collector/.env.example):
  MYSQL_HOST, MYSQL_PORT (int), MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
  MYSQL_CONNECT_TIMEOUT (int, seconds)
  DB_CATEGORY (string, default "Navigation")
  LOAD_TO_DB (set to 1 to load into DB after scrape, when running dev_main/main)
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

# Ensure src dir is on path so "config" resolves when run as python -m src.load_to_db
_src_dir = Path(__file__).resolve().parent
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

import pymysql
from dotenv import load_dotenv

from config import OUTPUT_DIR, OUTPUT_FILENAME

# Load .env from multiple locations so password is found regardless of run directory
def _load_env():
    # 1) Current working directory (e.g. when you run from group03 or data-collector)
    load_dotenv()
    # 2) Project root and data-collector (based on this file's path)
    if "__file__" in dir():
        _src = os.path.abspath(__file__)
        _data_collector = os.path.dirname(os.path.dirname(_src))
        _project_root = os.path.dirname(_data_collector)
        load_dotenv(os.path.join(_project_root, ".env"))
        load_dotenv(os.path.join(_data_collector, ".env"))


_load_env()


def _env_int(key: str, default: int) -> int:
    """Read an integer from environment; use default if missing or invalid."""
    try:
        return int(os.environ.get(key, str(default)))
    except (TypeError, ValueError):
        return default


def get_connection():
    if not os.environ.get("MYSQL_PASSWORD"):
        print("MYSQL_PASSWORD is not set.")
        print("Create a .env file in your project root (group03) or in data-collector/ with:")
        print("  MYSQL_PASSWORD=your_password")
        sys.exit(1)
    port = _env_int("MYSQL_PORT", 3306)
    connect_timeout = _env_int("MYSQL_CONNECT_TIMEOUT", 10)
    return pymysql.connect(
        host=os.environ.get("MYSQL_HOST", "db-5308.cs.dal.ca"),
        port=port,
        user=os.environ.get("MYSQL_USER", "CSCI5308_4_DEVINT_USER"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get("MYSQL_DATABASE", "CSCI5308_4_DEVINT"),
        connect_timeout=connect_timeout,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def load_pages_from_json():
    path = OUTPUT_DIR / OUTPUT_FILENAME
    if not path.exists():
        print(f"File not found: {path}")
        print("Run the scraper first (e.g. python -m src.dev_main or python -m src.main).")
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_pages_to_db(pages, category=None):
    if not pages:
        print("No pages to load.")
        return 0
    if category is None:
        category = os.environ.get("DB_CATEGORY", "Navigation")
    conn = None
    try:
        conn = get_connection()
        last_scraped = date.today()
        inserted = 0
        updated = 0
        with conn.cursor() as cursor:
            for page in pages:
                url = page.get("url")
                title = page.get("title") or "(no title)"
                if not url:
                    continue
                h1 = page.get("h1") or None
                summary = page.get("summary") or None
                content_for_matching = page.get("content_for_matching") or None
                headings = page.get("headings")
                headings_json = json.dumps(headings) if headings is not None else None
                # WEBSITE_PAGE: upsert by url (all columns from scraped_pages.json)
                cursor.execute(
                    """
                    INSERT INTO WEBSITE_PAGE (url, page_title, h1, summary, category, last_scraped, content_for_matching, headings)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        page_title = VALUES(page_title),
                        h1 = VALUES(h1),
                        summary = VALUES(summary),
                        category = VALUES(category),
                        last_scraped = VALUES(last_scraped),
                        content_for_matching = VALUES(content_for_matching),
                        headings = VALUES(headings)
                    """,
                    (url, title, h1, summary, category, last_scraped, content_for_matching, headings_json),
                )
                if cursor.rowcount == 1:
                    inserted += 1
                else:
                    updated += 1
                cursor.execute("SELECT page_id FROM WEBSITE_PAGE WHERE url = %s", (url,))
                row = cursor.fetchone()
                if not row:
                    continue
                page_id = row["page_id"]
                # SCRAPED_CONTENT: one row per page
                raw_text = content_for_matching or " ".join(
                    filter(None, [page.get("title"), page.get("h1"), page.get("summary")])
                )
                cleaned_text = raw_text
                cursor.execute("DELETE FROM SCRAPED_CONTENT WHERE page_id = %s", (page_id,))
                cursor.execute(
                    """
                    INSERT INTO SCRAPED_CONTENT (page_id, raw_text, cleaned_text)
                    VALUES (%s, %s, %s)
                    """,
                    (page_id, raw_text, cleaned_text),
                )
                # PAGE_LINK: replace links for this page
                cursor.execute("DELETE FROM PAGE_LINK WHERE page_id = %s", (page_id,))
                for link in page.get("links") or []:
                    link_url = link.get("url") or ""
                    link_text = (link.get("text") or "").strip() or None
                    if link_url:
                        cursor.execute(
                            "INSERT INTO PAGE_LINK (page_id, link_url, link_text) VALUES (%s, %s, %s)",
                            (page_id, link_url, link_text),
                        )
                # PAGE_CONTACT: replace contacts for this page
                cursor.execute("DELETE FROM PAGE_CONTACT WHERE page_id = %s", (page_id,))
                for contact in page.get("contacts") or []:
                    contact_value = (contact or "").strip()
                    if contact_value:
                        cursor.execute(
                            "INSERT INTO PAGE_CONTACT (page_id, contact_value) VALUES (%s, %s)",
                            (page_id, contact_value),
                        )
        conn.commit()
        print(f"WEBSITE_PAGE: {inserted} inserted, {updated} updated.")
        print(f"SCRAPED_CONTENT: {len(pages)} rows written.")
        print("PAGE_LINK and PAGE_CONTACT updated per page.")
        return len(pages)
    except pymysql.err.OperationalError as e:
        print(f"MySQL error: {e}")
        if "Access denied" in str(e):
            print("Fix: Set MYSQL_PASSWORD in .env (in project root or data-collector/)")
        else:
            print("Fix: Start SSH tunnel if required: ssh -L 3306:localhost:3306 student@csci5308-vm4.research.cs.dal.ca")
        sys.exit(1)
    except pymysql.err.ProgrammingError as e:
        print(f"MySQL schema error: {e}")
        print("Run database/create_tables.sql to create WEBSITE_PAGE, SCRAPED_CONTENT, PAGE_LINK, PAGE_CONTACT.")
        sys.exit(1)
    finally:
        if conn and conn.open:
            conn.close()


def main():
    print("Loading scraped pages from JSON...")
    pages = load_pages_from_json()
    if pages is None:
        sys.exit(1)
    print(f"Found {len(pages)} pages in {OUTPUT_DIR / OUTPUT_FILENAME}")
    print("Connecting to MySQL and writing WEBSITE_PAGE + SCRAPED_CONTENT...")
    save_pages_to_db(pages)
    print("Done.")


if __name__ == "__main__":
    main()
