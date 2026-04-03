#!/usr/bin/env python3
"""
Backfill embedding_json for all content_chunks using local sentence-transformers.
Run after adding the embedding column.
Requires: pip install sentence-transformers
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
MIN_EMBED_TEXT_LENGTH = 50
PREVIEW_FAIL_LIMIT = 3
PROGRESS_EVERY_N = 10
PERCENT_MULTIPLIER = 100


def _check_embeddings_available():
    if embeddings_available():
        return
    print("Embeddings not available. Install: pip install sentence-transformers")
    sys.exit(1)


def _get_db_connection_or_exit():
    try:
        return get_connection()
    except Exception as e:
        print("Database connection failed. Check .env:")
        print("DB_HOST, DB_USER, DB_PASSWORD, DB_NAME")
        print(f"Error: {e}")
        sys.exit(1)


def _fetch_rows_for_embedding(conn):
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT chunk_id, chunk_text
            FROM content_chunks
            WHERE chunk_text IS NOT NULL
              AND LENGTH(chunk_text) > %s
            """,
            (MIN_EMBED_TEXT_LENGTH,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()


def _open_update_cursor():
    try:
        update_conn = get_connection()
        return update_conn, update_conn.cursor()
    except Exception as e:
        print(f"Failed to open connection for updates: {e}")
        return None, None


def _log_progress(current, total, updated, failed):
    if current == 1 or current % PROGRESS_EVERY_N == 0 or current == total:
        pct = PERCENT_MULTIPLIER * current // total
        print(
            f"  [{current}/{total}] {pct}% ... "
            f"(updated={updated}, failed={failed})",
            flush=True,
        )


def _process_single_row(update_cur, update_conn, row, failed):
    chunk_id = row["chunk_id"]
    text = (row["chunk_text"] or "").strip()
    if not text:
        return 0, failed

    emb = get_embedding(text)
    if emb is None:
        failed += 1
        if failed <= PREVIEW_FAIL_LIMIT:
            print(f"  Skip chunk_id={chunk_id} (embedding failed)")
        return 0, failed

    try:
        update_cur.execute(
            "UPDATE content_chunks SET embedding_json = %s WHERE chunk_id = %s",
            (json.dumps(emb), chunk_id),
        )
        update_conn.commit()
        return 1, failed
    except Exception as e:
        print(f"  DB error chunk_id={chunk_id}: {e}")
        return 0, failed + 1


def _embed_rows(rows):
    total = len(rows)
    print(f"Fetched {total} chunks from DB. Embedding with local model...")
    updated = 0
    failed = 0

    update_conn, update_cur = _open_update_cursor()
    if update_conn is None or update_cur is None:
        return

    try:
        for i, row in enumerate(rows):
            current = i + 1
            if i == 0:
                print(f"  [1/{total}] Starting first chunk (model may load)...")

            updated_inc, failed = _process_single_row(
                update_cur, update_conn, row, failed
            )
            updated += updated_inc
            _log_progress(current, total, updated, failed)
            time.sleep(RATE_LIMIT_DELAY)
    finally:
        update_cur.close()
        update_conn.close()

    print(f"Done. Updated {updated}, failed {failed}.")


def main():
    _check_embeddings_available()
    conn = _get_db_connection_or_exit()
    try:
        rows = _fetch_rows_for_embedding(conn)
    finally:
        conn.close()

    if not rows:
        print("No chunks to embed.")
        return
    _embed_rows(rows)


if __name__ == "__main__":
    main()