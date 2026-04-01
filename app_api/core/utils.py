"""File upload utilities."""

from database.connection import get_connection
from datetime import datetime

CHUNK_SIZE = 1000


def chunk_text(text, chunk_size=CHUNK_SIZE):
    """Split text into fixed-size chunks."""
    chunks = []
    idx = 0
    while text:
        piece = text[:chunk_size]
        text = text[chunk_size:]
        chunks.append({
            "chunk_index": idx,
            "chunk_text": piece,
            "token_count": len(piece.split()),
        })
        idx += 1
    return chunks


def _upsert_url(cursor, url):
    """Insert or reactivate a URL row. Returns url_id."""
    sql = (
        "INSERT INTO urls (url, content_type, http_status)"
        " VALUES (%s, %s, %s)"
        " ON DUPLICATE KEY UPDATE is_active=TRUE"
    )
    cursor.execute(sql, (url, "file", 200))

    cursor.execute(
        "SELECT url_id FROM urls WHERE url=%s", (url,)
    )
    return cursor.fetchone()[0]


def _upsert_file(cursor, url_id, data):
    """Insert or update a file row. Returns file_id."""
    now = datetime.now()
    cols = (
        "url_id, file_name, file_type, file_size,"
        " extracted_text, last_processed, process_status"
    )
    placeholders = "%s, %s, %s, %s, %s, %s, %s"
    update = (
        "extracted_text=%s,"
        " last_processed=%s,"
        " process_status=%s"
    )
    sql = (
        f"INSERT INTO files ({cols})"
        f" VALUES ({placeholders})"
        f" ON DUPLICATE KEY UPDATE {update}"
    )
    params = (
        url_id,
        data["file_name"],
        data["file_type"],
        data["file_size"],
        data["extracted_text"],
        now,
        "processed",
        data["extracted_text"],
        now,
        "processed",
    )
    cursor.execute(sql, params)

    cursor.execute(
        "SELECT file_id FROM files WHERE url_id=%s",
        (url_id,),
    )
    return cursor.fetchone()[0]


def _insert_chunks(cursor, file_id, chunks):
    """Bulk-insert content chunks for a file."""
    sql = (
        "INSERT INTO content_chunks"
        " (source_type, source_id,"
        " chunk_text, chunk_index, token_count)"
        " VALUES (%s, %s, %s, %s, %s)"
    )
    for c in chunks:
        params = (
            "file",
            file_id,
            c["chunk_text"],
            c["chunk_index"],
            c["token_count"],
        )
        cursor.execute(sql, params)


def save_file_to_db(file_data):
    """Persist uploaded file data to MySQL."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        url = file_data["url"]
        url_id = _upsert_url(cursor, url)
        file_id = _upsert_file(cursor, url_id, file_data)
        _insert_chunks(
            cursor, file_id, file_data["chunks"]
        )
        conn.commit()
        return True
    except Exception as exc:
        url = file_data.get("url", "?")
        print(f"[ERROR] DB insert failed for {url}: {exc}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()
