#!/usr/bin/env python3
"""
Import page content from JSON files into the database and populate content_chunks.

This gets page data (from e.g. graduate_pages_content.json)
into content_chunks
so the chat can search both web pages AND files.

Usage:
  python scripts/import_json_and_chunk_pages.py

Reads from: data_collector/output/{scope}_pages_content.json
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_connection
from data_collector.persistence.page_storage import import_json_to_db

CHUNK_SIZE = 1000
MIN_PAGE_TEXT_LENGTH = 50
COMMIT_INTERVAL = 100

SCOPES = ["graduate", "programs", "admin", "admissions", "study", "campus"]


def chunk_text(text: str) -> list:
    chunks = []
    index = 0
    while text:
        chunk = text[:CHUNK_SIZE].strip()
        if chunk:
            chunks.append((chunk, index, len(chunk.split())))
        text = text[CHUNK_SIZE:]
        index += 1
    return chunks


def backfill_page_chunks():
    """Create content_chunks from all pages in the pages table."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("DELETE FROM content_chunks WHERE source_type = 'page'")
    conn.commit()
    print("Cleared existing page chunks.")

    cursor.execute(
        """
        SELECT page_id, cleaned_text
        FROM pages
        WHERE cleaned_text IS NOT NULL
          AND LENGTH(cleaned_text) > %s
        """,
        (MIN_PAGE_TEXT_LENGTH,),
    )
    rows = cursor.fetchall()
    print(f"Processing {len(rows)} pages into chunks...")

    inserted = 0
    for row in rows:
        page_id = row["page_id"]
        text = row["cleaned_text"] or ""
        chunks = chunk_text(text)
        for chunk_text_val, idx, tok in chunks:
            cursor.execute(
                """
                INSERT INTO content_chunks (
                    source_type,
                    source_id,
                    chunk_text,
                    chunk_index,
                    token_count
                )
                VALUES ('page', %s, %s, %s, %s)
                """,
                (page_id, chunk_text_val, idx, tok),
            )
            inserted += 1
        if inserted > 0 and inserted % COMMIT_INTERVAL == 0:
            conn.commit()
            print(f"  {inserted} chunks...")

    conn.commit()
    cursor.close()
    conn.close()
    print(f"Done. Inserted {inserted} page chunks into content_chunks.")
    return inserted


def main():
    base_dir = Path(__file__).resolve().parent.parent
    output_dir = base_dir / "data_collector" / "output"

    if not output_dir.exists():
        print(f"Error: Output directory not found: {output_dir}")
        sys.exit(1)

    total_imported = 0
    for scope in SCOPES:
        json_file = output_dir / f"{scope}_pages_content.json"
        if json_file.exists():
            count = import_json_to_db(str(json_file))
            total_imported += count
        else:
            print(f"Skipping {scope} (file not found: {json_file.name})")

    if total_imported == 0:
        print("\nNo pages imported. Check that JSON files exist in data_collector/output/")
        sys.exit(1)

    print(f"\nImported {total_imported} pages. Now creating content chunks...")
    backfill_page_chunks()
    print(
        "\nPage content is now in content_chunks. "
        "The chat can search both pages and files."
    )


if __name__ == "__main__":
    main()