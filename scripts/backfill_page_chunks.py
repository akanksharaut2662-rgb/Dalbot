#!/usr/bin/env python3
"""
Backfill content_chunks from pages table (for chat/search).
Run after scraping: python scripts/backfill_page_chunks.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_connection

CHUNK_SIZE = 1000
MIN_PAGE_TEXT_LENGTH = 100
COMMIT_INTERVAL = 100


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


def main():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Remove existing page chunks (idempotent re-run)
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
    print(f"Processing {len(rows)} pages...")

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
    print(f"Done. Inserted {inserted} page chunks.")


if __name__ == "__main__":
    main()
