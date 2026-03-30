# data_collector/persistence/file_storage.py
from datetime import datetime

from database.connection import get_connection

from ..file_processing.chunker import chunk_text, token_count


URL_UPSERT_QUERY = """
INSERT INTO urls (url, content_type, http_status, is_active, last_checked)
VALUES (%s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    content_type = %s,
    http_status = %s,
    is_active = %s,
    last_checked = %s
"""

FILE_UPDATE_QUERY = """
UPDATE files
SET file_name = %s,
    file_type = %s,
    file_size = %s,
    extracted_text = %s,
    last_processed = %s,
    process_status = %s
WHERE file_id = %s
"""

FILE_INSERT_QUERY = """
INSERT INTO files (
    url_id,
    file_name,
    file_type,
    file_size,
    extracted_text,
    last_processed,
    process_status
)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

CHUNK_INSERT_QUERY = """
INSERT INTO content_chunks (source_type, source_id, chunk_text, chunk_index, token_count)
VALUES (%s, %s, %s, %s, %s)
"""


def _upsert_file_url(cursor, url):
    now = datetime.now()
    params = (url, "file", 200, True, now, "file", 200, True, now)
    cursor.execute(URL_UPSERT_QUERY, params)
    cursor.execute("SELECT url_id FROM urls WHERE url = %s", (url,))
    return cursor.fetchone()[0]


def _get_existing_file(cursor, url_id):
    cursor.execute(
        "SELECT file_id, extracted_text FROM files WHERE url_id = %s",
        (url_id,),
    )
    return cursor.fetchone()


def _update_file_content(
    cursor,
    file_id,
    file_name,
    file_type,
    file_size,
    extracted_text,
):
    params = (
        file_name,
        file_type,
        file_size,
        extracted_text,
        datetime.now(),
        "processed",
        file_id,
    )
    cursor.execute(FILE_UPDATE_QUERY, params)
    cursor.execute(
        "DELETE FROM content_chunks WHERE source_type = %s AND source_id = %s",
        ("file", file_id),
    )


def _touch_file_timestamp(cursor, file_id):
    cursor.execute(
        """
        UPDATE files
        SET last_processed = %s
        WHERE file_id = %s
        """,
        (datetime.now(), file_id),
    )


def _insert_new_file(cursor, url_id, file_name, file_type, file_size, extracted_text):
    params = (
        url_id,
        file_name,
        file_type,
        file_size,
        extracted_text,
        datetime.now(),
        "processed",
    )
    cursor.execute(FILE_INSERT_QUERY, params)
    return cursor.lastrowid


def _insert_file_chunks(cursor, file_id, extracted_text):
    chunks = chunk_text(extracted_text)
    for idx, chunk in enumerate(chunks):
        cursor.execute(
            CHUNK_INSERT_QUERY,
            ("file", file_id, chunk, idx, token_count(chunk)),
        )
    return len(chunks)


def save_to_database(url, file_name, file_type, file_size, extracted_text):
    """
    Save or update file in database with incremental update support
    """
    conn = get_connection()
    cursor = conn.cursor()

    try:
        url_id = _upsert_file_url(cursor, url)
        existing = _get_existing_file(cursor, url_id)

        if existing:
            file_id, old_text = existing
            if old_text != extracted_text:
                print(f"[UPDATE] Content changed for: {file_name}")
                _update_file_content(
                    cursor,
                    file_id,
                    file_name,
                    file_type,
                    file_size,
                    extracted_text,
                )
            else:
                print(f"[SKIP] No changes for: {file_name}")
                _touch_file_timestamp(cursor, file_id)
                conn.commit()
                return True
        else:
            print(f"[NEW] Inserting new file: {file_name}")
            file_id = _insert_new_file(
                cursor,
                url_id,
                file_name,
                file_type,
                file_size,
                extracted_text,
            )

        if extracted_text and extracted_text.strip():
            chunk_count = _insert_file_chunks(cursor, file_id, extracted_text)
            print(f"[CHUNKS] Created {chunk_count} chunks for: {file_name}")

        conn.commit()
        return True

    except Exception as e:
        print(f"[ERROR] DB operation failed for {url}: {e}")
        conn.rollback()
        return False

    finally:
        cursor.close()
        conn.close()
