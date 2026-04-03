"""
Test Script - Verify Imported Data
Run this to check if your scraped data was stored correctly
"""

import mysql.connector
from dotenv import load_dotenv
import os
import json

load_dotenv()

SECTION_WIDTH = 70
DB_DEFAULT_PORT = 3306
SAMPLE_LIMIT = 5
PREVIEW_ITEMS = 3
URL_PREVIEW_LEN = 70
TITLE_PREVIEW_LEN = 60
CONTENT_PREVIEW_LEN = 100
IDX_PAGE_ID = 0
IDX_URL = 1
IDX_TITLE = 2
IDX_HEADINGS = 3
IDX_PARAGRAPHS = 4
IDX_LINKS = 5
SCOPE_GRADUATE = "https://www.dal.ca/academics/programs/graduate"
SCOPE_PROGRAMS = "https://www.dal.ca/academics/programs/"
SCOPE_ADMIN = "https://www.dal.ca/dept/"
SCOPE_ADMISSIONS = "https://www.dal.ca/admissions/"
SCOPE_STUDY = "https://www.dal.ca/study/program-sites"
SCOPE_CAMPUS = "https://www.dal.ca/campus"


def _print_section_header(title):
    print("\n" + "=" * SECTION_WIDTH)
    print(title)
    print("=" * SECTION_WIDTH)


def _print_preview_list(title, values):
    print(f"\n{title} ({len(values)}):")
    for index, value in enumerate(values[:PREVIEW_ITEMS], 1):
        print(f"  {index}. {value}")

    remaining = len(values) - PREVIEW_ITEMS
    if remaining > 0:
        print(f"  ... and {remaining} more")


def _print_first_paragraph(content):
    print(f"\nContent Paragraphs ({len(content)}):")
    if content:
        preview = content[0][:CONTENT_PREVIEW_LEN]
        print(f"  First paragraph: {preview}...")


def get_connection():
    """Get database connection"""
    db_port = int(os.getenv("DB_PORT", DB_DEFAULT_PORT))
    db_config = {
        "host": os.getenv("DB_HOST"),
        "port": db_port,
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME"),
    }
    return mysql.connector.connect(**db_config)


def verify_basic_stats():
    """Test 1: Check basic statistics"""
    print("\n" + "=" * SECTION_WIDTH)
    print("TEST 1: BASIC STATISTICS")
    print("=" * SECTION_WIDTH)

    conn = get_connection()
    cursor = conn.cursor()

    # Total pages
    cursor.execute("SELECT COUNT(*) FROM pages")
    total_pages = cursor.fetchone()[0]
    print(f" Total pages imported: {total_pages}")

    # Total URLs
    cursor.execute("SELECT COUNT(*) FROM urls WHERE content_type='page'")
    total_urls = cursor.fetchone()[0]
    print(f" Total URLs registered: {total_urls}")

    # Check if numbers match
    if total_pages == total_urls:
        print(" Data integrity: PASS (pages match URLs)")
    else:
        print(f" Data integrity: WARNING (pages={total_pages}, urls={total_urls})")

    cursor.close()
    conn.close()


def verify_sample_pages():
    """Test 2: View sample pages"""
    print("\n" + "=" * SECTION_WIDTH)
    print("TEST 2: SAMPLE PAGES")
    print("=" * SECTION_WIDTH)

    conn = get_connection()
    cursor = conn.cursor()

    # Get sample pages
    query_lines = []
    query_lines.append("SELECT p.page_id, u.url, p.title,")
    query_lines.append("       JSON_LENGTH(p.headings) as num_headings,")
    query_lines.append("       JSON_LENGTH(p.main_content) as num_paragraphs,")
    query_lines.append("       JSON_LENGTH(p.links) as num_links")
    query_lines.append("FROM pages p")
    query_lines.append("JOIN urls u ON p.url_id = u.url_id")
    query_lines.append("LIMIT %s")
    sample_pages_query = "\n".join(query_lines)
    cursor.execute(sample_pages_query, (SAMPLE_LIMIT,))

    print("\nShowing 5 sample pages:\n")
    for row in cursor.fetchall():
        page_id = row[IDX_PAGE_ID]
        url = row[IDX_URL]
        title = row[IDX_TITLE]
        num_headings = row[IDX_HEADINGS]
        num_paragraphs = row[IDX_PARAGRAPHS]
        num_links = row[IDX_LINKS]
        print(f"Page ID: {page_id}")
        print(f"  URL: {url[:URL_PREVIEW_LEN]}...")
        print(f"  Title: {title[:TITLE_PREVIEW_LEN]}...")
        print(f"  Headings: {num_headings}")
        print(f"  Paragraphs: {num_paragraphs}, Links: {num_links}")
        print()

    cursor.close()
    conn.close()


def verify_search_functionality():
    """Test 3: Search for a keyword"""
    print("=" * SECTION_WIDTH)
    print("TEST 3: SEARCH FUNCTIONALITY")
    print("=" * SECTION_WIDTH)

    conn = get_connection()
    cursor = conn.cursor()

    # Search for "computer science"
    search_term = "computer science"
    print(f"\nSearching for: '{search_term}'\n")

    query_lines = []
    query_lines.append("SELECT p.page_id, u.url, p.title")
    query_lines.append("FROM pages p")
    query_lines.append("JOIN urls u ON p.url_id = u.url_id")
    query_lines.append("WHERE p.cleaned_text LIKE %s")
    query_lines.append("LIMIT %s")
    search_query = "\n".join(query_lines)
    search_like = f"%{search_term}%"
    cursor.execute(search_query, (search_like, SAMPLE_LIMIT))

    results = cursor.fetchall()

    if results:
        print(
            f" Found {len(results)} pages mentioning "
            f"'{search_term}':\n"
        )
        for result_row in results:
            page_id = result_row[IDX_PAGE_ID]
            url = result_row[IDX_URL]
            title = result_row[IDX_TITLE]
            print(f"  • {title[:TITLE_PREVIEW_LEN]}...")
            print(f"    {url[:URL_PREVIEW_LEN]}...")
            print()
    else:
        print(f" No pages found with '{search_term}'")

    cursor.close()
    conn.close()


def verify_data_content():
    """Test 4: Check actual content"""
    print("=" * SECTION_WIDTH)
    print("TEST 4: DATA CONTENT VERIFICATION")
    print("=" * SECTION_WIDTH)

    conn = get_connection()
    cursor = conn.cursor()

    # Get one page with full details
    query_lines = []
    query_lines.append("SELECT p.page_id, u.url, p.title,")
    query_lines.append("       p.headings, p.main_content, p.links")
    query_lines.append("FROM pages p")
    query_lines.append("JOIN urls u ON p.url_id = u.url_id")
    query_lines.append("LIMIT 1")
    content_query = "\n".join(query_lines)
    cursor.execute(content_query)

    result = cursor.fetchone()

    if result:
        page_id = result[IDX_PAGE_ID]
        url = result[IDX_URL]
        title = result[IDX_TITLE]
        headings_json = result[IDX_HEADINGS]
        content_json = result[IDX_PARAGRAPHS]
        links_json = result[IDX_LINKS]

        print(f"\nDetailed view of Page ID {page_id}:\n")
        print(f"URL: {url}")
        print(f"Title: {title}")

        # Parse JSON
        headings = json.loads(headings_json)
        content = json.loads(content_json)
        links = json.loads(links_json)

        _print_preview_list("Headings", headings)
        _print_first_paragraph(content)
        _print_preview_list("Links", links)
    else:
        print("No pages found in database")

    cursor.close()
    conn.close()


def verify_by_scope():
    """Test 5: Check pages by scope"""
    print("\n" + "=" * SECTION_WIDTH)
    print("TEST 5: PAGES BY SCOPE")
    print("=" * SECTION_WIDTH)

    conn = get_connection()
    cursor = conn.cursor()

    scopes = {}
    scopes["graduate"] = SCOPE_GRADUATE
    scopes["programs"] = SCOPE_PROGRAMS
    scopes["admin"] = SCOPE_ADMIN
    scopes["admissions"] = SCOPE_ADMISSIONS
    scopes["study"] = SCOPE_STUDY
    scopes["campus"] = SCOPE_CAMPUS

    print("\nPages per scope:\n")

    total = 0
    for scope_name, scope_prefix in scopes.items():
        query_lines = []
        query_lines.append("SELECT COUNT(*)")
        query_lines.append("FROM urls u")
        query_lines.append("JOIN pages p ON u.url_id = p.url_id")
        query_lines.append("WHERE u.url LIKE %s")
        scope_query = "\n".join(query_lines)
        scope_pattern = f"{scope_prefix}%"
        cursor.execute(scope_query, (scope_pattern,))

        count = cursor.fetchone()[0]
        print(f"  {scope_name:15} : {count:4} pages")
        total += count

    print(f"  {'-' * 25}")
    print(f"  {'TOTAL':15} : {total:4} pages")

    cursor.close()
    conn.close()


def run_all_tests():
    """Run all tests"""
    print("\n" + "#" * SECTION_WIDTH)
    print("#" + " "*20 + "DATABASE VERIFICATION TESTS" + " "*22 + "#")
    print("#" * SECTION_WIDTH)

    try:
        verify_basic_stats()
        verify_sample_pages()
        verify_search_functionality()
        verify_data_content()
        verify_by_scope()

        print("\n" + "#" * SECTION_WIDTH)
        print("#" + " "*24 + "ALL TESTS COMPLETED" + " "*26 + "#")
        print("#" * SECTION_WIDTH + "\n")

    except Exception as e:
        print(f"\n Error running tests: {e}")


if __name__ == "__main__":
    run_all_tests()