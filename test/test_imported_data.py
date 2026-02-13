"""
Test Script - Verify Imported Data
Run this to check if your scraped data was stored correctly
"""

import mysql.connector
from dotenv import load_dotenv
import os
import json

load_dotenv()


def get_connection():
    """Get database connection"""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


def test_basic_stats():
    """Test 1: Check basic statistics"""
    print("\n" + "="*70)
    print("TEST 1: BASIC STATISTICS")
    print("="*70)

    conn = get_connection()
    cursor = conn.cursor()

    # Total pages
    cursor.execute("SELECT COUNT(*) FROM pages")
    total_pages = cursor.fetchone()[0]
    print(f"✓ Total pages imported: {total_pages}")

    # Total URLs
    cursor.execute("SELECT COUNT(*) FROM urls WHERE content_type='page'")
    total_urls = cursor.fetchone()[0]
    print(f"✓ Total URLs registered: {total_urls}")

    # Check if numbers match
    if total_pages == total_urls:
        print("✓ Data integrity: PASS (pages match URLs)")
    else:
        print(f"⚠ Data integrity: WARNING (pages={total_pages}, urls={total_urls})")

    cursor.close()
    conn.close()


def test_sample_pages():
    """Test 2: View sample pages"""
    print("\n" + "="*70)
    print("TEST 2: SAMPLE PAGES")
    print("="*70)

    conn = get_connection()
    cursor = conn.cursor()

    # Get 5 sample pages
    cursor.execute("""
        SELECT p.page_id, u.url, p.title, 
               JSON_LENGTH(p.headings) as num_headings,
               JSON_LENGTH(p.main_content) as num_paragraphs,
               JSON_LENGTH(p.links) as num_links
        FROM pages p
        JOIN urls u ON p.url_id = u.url_id
        LIMIT 5
    """)

    print("\nShowing 5 sample pages:\n")
    for row in cursor.fetchall():
        page_id, url, title, num_headings, num_paragraphs, num_links = row
        print(f"Page ID: {page_id}")
        print(f"  URL: {url[:70]}...")
        print(f"  Title: {title[:60]}...")
        print(f"  Headings: {num_headings}, Paragraphs: {num_paragraphs}, Links: {num_links}")
        print()

    cursor.close()
    conn.close()


def test_search_functionality():
    """Test 3: Search for a keyword"""
    print("="*70)
    print("TEST 3: SEARCH FUNCTIONALITY")
    print("="*70)

    conn = get_connection()
    cursor = conn.cursor()

    # Search for "computer science"
    search_term = "computer science"
    print(f"\nSearching for: '{search_term}'\n")

    cursor.execute("""
        SELECT p.page_id, u.url, p.title
        FROM pages p
        JOIN urls u ON p.url_id = u.url_id
        WHERE p.cleaned_text LIKE %s
        LIMIT 5
    """, (f"%{search_term}%",))

    results = cursor.fetchall()

    if results:
        print(f"✓ Found {len(results)} pages mentioning '{search_term}':\n")
        for page_id, url, title in results:
            print(f"  • {title[:60]}...")
            print(f"    {url[:70]}...")
            print()
    else:
        print(f"⚠ No pages found with '{search_term}'")

    cursor.close()
    conn.close()


def test_data_content():
    """Test 4: Check actual content"""
    print("="*70)
    print("TEST 4: DATA CONTENT VERIFICATION")
    print("="*70)

    conn = get_connection()
    cursor = conn.cursor()

    # Get one page with full details
    cursor.execute("""
        SELECT p.page_id, u.url, p.title, p.headings, p.main_content, p.links
        FROM pages p
        JOIN urls u ON p.url_id = u.url_id
        LIMIT 1
    """)

    result = cursor.fetchone()

    if result:
        page_id, url, title, headings_json, content_json, links_json = result

        print(f"\nDetailed view of Page ID {page_id}:\n")
        print(f"URL: {url}")
        print(f"Title: {title}")

        # Parse JSON
        headings = json.loads(headings_json)
        content = json.loads(content_json)
        links = json.loads(links_json)

        print(f"\nHeadings ({len(headings)}):")
        for i, heading in enumerate(headings[:3], 1):
            print(f"  {i}. {heading}")
        if len(headings) > 3:
            print(f"  ... and {len(headings) - 3} more")

        print(f"\nContent Paragraphs ({len(content)}):")
        if content:
            print(f"  First paragraph: {content[0][:100]}...")

        print(f"\nLinks ({len(links)}):")
        for i, link in enumerate(links[:3], 1):
            print(f"  {i}. {link}")
        if len(links) > 3:
            print(f"  ... and {len(links) - 3} more")
    else:
        print("⚠ No pages found in database")

    cursor.close()
    conn.close()


def test_by_scope():
    """Test 5: Check pages by scope"""
    print("\n" + "="*70)
    print("TEST 5: PAGES BY SCOPE")
    print("="*70)

    conn = get_connection()
    cursor = conn.cursor()

    scopes = {
        "graduate": "https://www.dal.ca/academics/programs/graduate",
        "programs": "https://www.dal.ca/academics/programs/",
        "admin": "https://www.dal.ca/dept/",
        "admissions": "https://www.dal.ca/admissions/",
        "study": "https://www.dal.ca/study/program-sites",
        "campus": "https://www.dal.ca/campus"
    }

    print("\nPages per scope:\n")

    total = 0
    for scope_name, scope_prefix in scopes.items():
        cursor.execute("""
            SELECT COUNT(*) 
            FROM urls u
            JOIN pages p ON u.url_id = p.url_id
            WHERE u.url LIKE %s
        """, (f"{scope_prefix}%",))

        count = cursor.fetchone()[0]
        print(f"  {scope_name:15} : {count:4} pages")
        total += count

    print(f"  {'-'*25}")
    print(f"  {'TOTAL':15} : {total:4} pages")

    cursor.close()
    conn.close()


def run_all_tests():
    """Run all tests"""
    print("\n" + "#"*70)
    print("#" + " "*20 + "DATABASE VERIFICATION TESTS" + " "*22 + "#")
    print("#"*70)

    try:
        test_basic_stats()
        test_sample_pages()
        test_search_functionality()
        test_data_content()
        test_by_scope()

        print("\n" + "#"*70)
        print("#" + " "*24 + "ALL TESTS COMPLETED" + " "*26 + "#")
        print("#"*70 + "\n")

    except Exception as e:
        print(f"\n✗ Error running tests: {e}")


if __name__ == "__main__":
    run_all_tests()