#!/usr/bin/env python3
"""
Backfill embedding_json for all content_chunks using local sentence-transformers.
Run after adding the embedding column. Requires: pip install sentence-transformers
Usage: python scripts/backfill_embeddings.py
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.connection import get_connection
from rag.embeddings_service import get_embedding, embeddings_available

RATE_LIMIT_DELAY = 0  # Local model; no API rate limit


def main():
    if not embeddings_available():
        print("Embeddings not available. Install: pip install sentence-transformers")
        sys.exit(1)

    try:
        conn = get_connection()
    except Exception as e:
        print(f"Database connection failed. Check .env: DB_HOST, DB_USER, DB_PASSWORD, DB_NAME.")
        print(f"Error: {e}")
        sys.exit(1)

    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT chunk_id, chunk_text
            FROM content_chunks
            WHERE chunk_text IS NOT NULL AND LENGTH(chunk_text) > 50
        """)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    if not rows:
        print("No chunks to embed.")
        return

    total = len(rows)
    print(f"Fetched {total} chunks from DB. Embedding with local model...")
    updated = 0
    failed = 0

    try:
        update_conn = get_connection()
        update_cur = update_conn.cursor()
    except Exception as e:
        print(f"Failed to open connection for updates: {e}")
        return

    try:
        for i, row in enumerate(rows):
            if i == 0:
                print("  [1/%d] Starting first chunk (model may load)..." % total)
            chunk_id = row["chunk_id"]
            text = (row["chunk_text"] or "").strip()
            if not text:
                continue

            emb = get_embedding(text)
            if emb is None:
                failed += 1
                if failed <= 3:
                    print(f"  Skip chunk_id={chunk_id} (embedding failed)")
                continue

            try:
                update_cur.execute(
                    "UPDATE content_chunks SET embedding_json = %s WHERE chunk_id = %s",
                    (json.dumps(emb), chunk_id),
                )
                update_conn.commit()
                updated += 1
            except Exception as e:
                print(f"  DB error chunk_id={chunk_id}: {e}")
                failed += 1

            n = i + 1
            if n == 1 or n % 10 == 0 or n == total:
                pct = 100 * n // total
                print(f"  [{n}/{total}] {pct}% ... (updated={updated}, failed={failed})", flush=True)
            time.sleep(RATE_LIMIT_DELAY)
    finally:
        update_cur.close()
        update_conn.close()

    print(f"Done. Updated {updated}, failed {failed}.")


if __name__ == "__main__":
    main()
