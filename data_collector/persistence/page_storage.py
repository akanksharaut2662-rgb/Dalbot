"""
Database Storage for Web Scraper Output.
Stores scraped page data from JSON files into MySQL database.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict

import mysql.connector
from dotenv import load_dotenv

load_dotenv()


CONTENT_TYPE_PAGE = "page"
SCRAPE_STATUS_COMPLETED = "completed"
HTTP_STATUS_OK = 200
URL_PREVIEW_LIMIT = 70

SELECT_URL_ID_BY_URL_QUERY = "SELECT url_id FROM urls WHERE url = %s"

def _build_update_url_status_query():
    query_lines = []
    query_lines.append("UPDATE urls")
    query_lines.append("SET content_type = %s,")
    query_lines.append("    http_status = %s,")
    query_lines.append("    last_checked = %s")
    query_lines.append("WHERE url_id = %s")
    return "\n".join(query_lines)


def _build_insert_url_query():
    query_lines = []
    query_lines.append("INSERT INTO urls (url, content_type, http_status, is_active)")
    query_lines.append("VALUES (%s, %s, %s, %s)")
    return "\n".join(query_lines)

SELECT_PAGE_ID_BY_URL_ID_QUERY = "SELECT page_id FROM pages WHERE url_id = %s"

def _build_update_page_query():
    query_lines = []
    query_lines.append("UPDATE pages")
    query_lines.append("SET title = %s,")
    query_lines.append("    headings = %s,")
    query_lines.append("    main_content = %s,")
    query_lines.append("    links = %s,")
    query_lines.append("    cleaned_text = %s,")
    query_lines.append("    last_scraped = %s,")
    query_lines.append("    scrape_status = %s")
    query_lines.append("WHERE url_id = %s")
    return "\n".join(query_lines)

def _build_insert_page_query():
    query_lines = []
    query_lines.append("INSERT INTO pages (")
    query_lines.append("    url_id,")
    query_lines.append("    title,")
    query_lines.append("    headings,")
    query_lines.append("    main_content,")
    query_lines.append("    links,")
    query_lines.append("    cleaned_text,")
    query_lines.append("    last_scraped,")
    query_lines.append("    scrape_status")
    query_lines.append(")")
    query_lines.append("VALUES (%s, %s, %s, %s, %s, %s, %s, %s)")
    return "\n".join(query_lines)


UPDATE_URL_STATUS_QUERY = _build_update_url_status_query()
INSERT_URL_QUERY = _build_insert_url_query()
UPDATE_PAGE_QUERY = _build_update_page_query()
INSERT_PAGE_QUERY = _build_insert_page_query()


def _serialize_page_fields(headings, main_content, links):
    headings_json = json.dumps(headings, ensure_ascii=False)
    main_content_json = json.dumps(main_content, ensure_ascii=False)
    links_json = json.dumps(links, ensure_ascii=False)
    return headings_json, main_content_json, links_json


def _build_cleaned_text(title, headings, main_content):
    return f"{title}\n" + "\n".join(headings) + "\n" + "\n".join(main_content)


def _build_page_payload(title, serialized_fields, cleaned_text):
    headings_json, main_content_json, links_json = serialized_fields
    payload = {}
    payload["title"] = title
    payload["headings_json"] = headings_json
    payload["main_content_json"] = main_content_json
    payload["links_json"] = links_json
    payload["cleaned_text"] = cleaned_text
    return payload


def _upsert_page_url(cursor, url):
    cursor.execute(SELECT_URL_ID_BY_URL_QUERY, (url,))
    result = cursor.fetchone()

    if result:
        url_id = result[0]
        params = (CONTENT_TYPE_PAGE, HTTP_STATUS_OK, datetime.now(), url_id)
        cursor.execute(UPDATE_URL_STATUS_QUERY, params)
        return url_id

    params = (url, CONTENT_TYPE_PAGE, HTTP_STATUS_OK, True)
    cursor.execute(INSERT_URL_QUERY, params)
    return cursor.lastrowid


def _upsert_page_record(
    cursor,
    url_id,
    page_payload,
):
    cursor.execute(SELECT_PAGE_ID_BY_URL_ID_QUERY, (url_id,))
    result = cursor.fetchone()

    if result:
        params = []
        params.append(page_payload["title"])
        params.append(page_payload["headings_json"])
        params.append(page_payload["main_content_json"])
        params.append(page_payload["links_json"])
        params.append(page_payload["cleaned_text"])
        params.append(datetime.now())
        params.append(SCRAPE_STATUS_COMPLETED)
        params.append(url_id)
        cursor.execute(UPDATE_PAGE_QUERY, params)
        return

    params = []
    params.append(url_id)
    params.append(page_payload["title"])
    params.append(page_payload["headings_json"])
    params.append(page_payload["main_content_json"])
    params.append(page_payload["links_json"])
    params.append(page_payload["cleaned_text"])
    params.append(datetime.now())
    params.append(SCRAPE_STATUS_COMPLETED)
    cursor.execute(INSERT_PAGE_QUERY, params)


def get_connection():
    """Get database connection."""
    host = os.getenv("DB_HOST")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    database = os.getenv("DB_NAME")

    return mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database,
    )


def store_page(page_data: Dict) -> bool:
    """Store one scraped page in the database."""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        url = page_data.get("url", "")
        title = page_data.get("title", "")
        headings = page_data.get("headings", [])
        main_content = page_data.get("main_content", [])
        links = page_data.get("links", [])

        serialized_fields = _serialize_page_fields(
            headings,
            main_content,
            links,
        )
        cleaned_text = _build_cleaned_text(title, headings, main_content)

        url_id = _upsert_page_url(cursor, url)
        page_payload = _build_page_payload(
            title,
            serialized_fields,
            cleaned_text,
        )
        _upsert_page_record(cursor, url_id, page_payload)

        conn.commit()
        return True

    except mysql.connector.Error as err:
        print(f"✗ Error storing page {page_data.get('url', '')}: {err}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


def import_json_to_db(json_file_path: str) -> int:
    """Import pages from a scope JSON file into the database."""
    print(f"\nImporting from: {json_file_path}")
    print("=" * 60)

    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        pages = data.get("pages", [])
        scope = data.get("scope", "unknown")

        print(f"Scope: {scope}")
        print(f"Total pages: {len(pages)}")

        if not pages:
            print("⚠ No pages found in JSON file")
            return 0

        success_count = 0

        for idx, page_data in enumerate(pages, 1):
            preview_url = page_data.get("url", "")[:URL_PREVIEW_LIMIT]
            print(f"[{idx}/{len(pages)}] Storing: {preview_url}...")

            if store_page(page_data):
                success_count += 1

        print(f"\n✓ Import completed: {success_count}/{len(pages)} pages stored")
        return success_count

    except FileNotFoundError:
        print(f"✗ Error: File not found - {json_file_path}")
        return 0
    except json.JSONDecodeError:
        print("✗ Error: Invalid JSON format")
        return 0
    except Exception as e:
        print(f"✗ Error: {e}")
        return 0


def import_all_scopes(output_dir: str = None) -> Dict[str, int]:
    """Import all known scope files from the output folder."""
    # Auto-detect output directory relative to this file
    if output_dir is None:
        # This file is in data_collector/persistence/page_storage.py
        # Output is in data_collector/output
        current_file = Path(__file__).resolve()
        output_dir = current_file.parent.parent / "output"
    else:
        output_dir = Path(output_dir)

    if not output_dir.exists():
        print(f"✗ Error: Directory not found - {output_dir}")
        return {}

    scopes = ["graduate", "programs", "admin", "admissions", "study", "campus"]
    results = {}

    print(f"\n{'#' * 60}")
    print("# IMPORTING ALL SCOPES")
    print(f"# Output directory: {output_dir}")
    print(f"{'#' * 60}\n")

    for scope in scopes:
        json_file = output_dir / f"{scope}_pages_content.json"

        if json_file.exists():
            count = import_json_to_db(str(json_file))
            results[scope] = count
        else:
            print(f"\n⚠ File not found: {json_file}")
            results[scope] = 0

    # Print summary
    print(f"\n{'#' * 60}")
    print("# SUMMARY")
    print(f"{'#' * 60}")

    total = 0
    for scope, count in results.items():
        print(f"{scope:15} : {count:4} pages")
        total += count

    print(f"{'=' * 60}")
    print(f"{'TOTAL':15} : {total:4} pages")
    print(f"{'=' * 60}\n")

    return results


def get_stats():
    """Print database statistics."""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        print(f"\n{'=' * 60}")
        print("DATABASE STATISTICS")
        print(f"{'=' * 60}")

        # Total pages
        cursor.execute("SELECT COUNT(*) FROM pages")
        total_pages = cursor.fetchone()[0]
        print(f"Total Pages: {total_pages}")

        # URLs by type
        cursor.execute("SELECT content_type, COUNT(*) FROM urls GROUP BY content_type")
        print("\nURLs by Type:")
        for content_type, count in cursor.fetchall():
            print(f"  - {content_type}: {count}")

        # Active URLs
        cursor.execute("SELECT COUNT(*) FROM urls WHERE is_active = 1")
        active = cursor.fetchone()[0]
        print(f"\nActive URLs: {active}")

        print(f"{'=' * 60}\n")

    except mysql.connector.Error as err:
        print(f"✗ Error: {err}")
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Store web scraper output to database"
    )
    action_choices = ["import", "import-all", "stats"]

    parser.add_argument(
        "--action",
        type=str,
        required=True,
        choices=action_choices,
        help="Action to perform"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="JSON file path (required for --action import)"
    )
    parser.add_argument(
        "--dir",
        type=str,
        help="Output directory containing scope JSON files"
    )

    args = parser.parse_args()

    if args.action == "import":
        if not args.file:
            print("✗ Error: --file is required for action 'import'")
            exit(1)
        import_json_to_db(args.file)

    elif args.action == "import-all":
        import_all_scopes(args.dir)

    elif args.action == "stats":
        get_stats()
