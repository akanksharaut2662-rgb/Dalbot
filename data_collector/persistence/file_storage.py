# data_collector/persistence/file_storage.py
from datetime import datetime

from database.connection import get_connection

from ..file_processing.chunker import chunk_text, token_count


CONTENT_TYPE_FILE = "file"
PROCESS_STATUS_PROCESSED = "processed"
HTTP_STATUS_OK = 200


def _build_url_upsert_query():
    query_lines = []
    query_lines.append("INSERT INTO urls (")
    query_lines.append("    url,")
    query_lines.append("    content_type,")
    query_lines.append("    http_status,")
    query_lines.append("    is_active,")
    query_lines.append("    last_checked")
    query_lines.append(")")
    query_lines.append("VALUES (%s, %s, %s, %s, %s)")
    query_lines.append("ON DUPLICATE KEY UPDATE")
    query_lines.append("    content_type = %s,")
    query_lines.append("    http_status = %s,")
    query_lines.append("    is_active = %s,")
    query_lines.append("    last_checked = %s")
    return "\n".join(query_lines)


def _build_file_update_query():
    query_lines = []
    query_lines.append("UPDATE files")
    query_lines.append("SET file_name = %s,")
    query_lines.append("    file_type = %s,")
    query_lines.append("    file_size = %s,")
    query_lines.append("    extracted_text = %s,")
    query_lines.append("    last_processed = %s,")
    query_lines.append("    process_status = %s")
    query_lines.append("WHERE file_id = %s")
    return "\n".join(query_lines)


def _build_file_insert_query():
    query_lines = []
    query_lines.append("INSERT INTO files (")
    query_lines.append("    url_id,")
    query_lines.append("    file_name,")
    query_lines.append("    file_type,")
    query_lines.append("    file_size,")
    query_lines.append("    extracted_text,")
    query_lines.append("    last_processed,")
    query_lines.append("    process_status")
    query_lines.append(")")
    query_lines.append("VALUES (%s, %s, %s, %s, %s, %s, %s)")
    return "\n".join(query_lines)


def _build_chunk_insert_query():
    query_lines = []
    query_lines.append("INSERT INTO content_chunks (")
    query_lines.append("    source_type,")
    query_lines.append("    source_id,")
    query_lines.append("    chunk_text,")
    query_lines.append("    chunk_index,")
    query_lines.append("    token_count")
    query_lines.append(")")
    query_lines.append("VALUES (%s, %s, %s, %s, %s)")
    return "\n".join(query_lines)


def _build_touch_query():
    query_lines = []
    query_lines.append("UPDATE files")
    query_lines.append("SET last_processed = %s")
    query_lines.append("WHERE file_id = %s")
    return "\n".join(query_lines)


URL_UPSERT_QUERY = _build_url_upsert_query()
FILE_UPDATE_QUERY = _build_file_update_query()
FILE_INSERT_QUERY = _build_file_insert_query()
CHUNK_INSERT_QUERY = _build_chunk_insert_query()
TOUCH_FILE_TIMESTAMP_QUERY = _build_touch_query()


def _build_file_payload(file_name, file_type, file_size, extracted_text):
    return {
        "file_name": file_name,
        "file_type": file_type,
        "file_size": file_size,
        "extracted_text": extracted_text,
    }


def _upsert_file_url(cursor, url):
    now = datetime.now()
    params = (
        url,
        CONTENT_TYPE_FILE,
        HTTP_STATUS_OK,
        True,
        now,
        CONTENT_TYPE_FILE,
        HTTP_STATUS_OK,
        True,
        now,
    )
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
    file_payload,
):
    params = []
    params.append(file_payload["file_name"])
    params.append(file_payload["file_type"])
    params.append(file_payload["file_size"])
    params.append(file_payload["extracted_text"])
    params.append(datetime.now())
    params.append(PROCESS_STATUS_PROCESSED)
    params.append(file_id)
    cursor.execute(FILE_UPDATE_QUERY, params)
    cursor.execute(
        "DELETE FROM content_chunks WHERE source_type = %s AND source_id = %s",
        ("file", file_id),
    )


def _touch_file_timestamp(cursor, file_id):
    params = (datetime.now(), file_id)
    cursor.execute(TOUCH_FILE_TIMESTAMP_QUERY, params)


def _insert_new_file(cursor, url_id, file_payload):
    params = []
    params.append(url_id)
    params.append(file_payload["file_name"])
    params.append(file_payload["file_type"])
    params.append(file_payload["file_size"])
    params.append(file_payload["extracted_text"])
    params.append(datetime.now())
    params.append(PROCESS_STATUS_PROCESSED)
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
    """Save or update a scraped file and its chunks."""
    conn = get_connection()
    cursor = conn.cursor()
    file_payload = _build_file_payload(
        file_name,
        file_type,
        file_size,
        extracted_text,
    )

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
                    file_payload,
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
                file_payload,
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
