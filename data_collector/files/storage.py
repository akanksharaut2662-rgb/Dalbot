# data_collector/files/storage.py
from datetime import datetime
from database.connection import get_connection
from files.chunker import chunk_text, token_count

def save_to_database(url, file_name, file_type, file_size, extracted_text):
    conn = get_connection()
    cursor = conn.cursor()

    # urls table
    cursor.execute("""
        INSERT IGNORE INTO urls (url, content_type, http_status, is_active)
        VALUES (%s, %s, %s, %s)
    """, (url, "file", 200, True))

    cursor.execute("SELECT url_id FROM urls WHERE url = %s", (url,))
    url_id = cursor.fetchone()[0]

    # files table
    cursor.execute("""
        INSERT INTO files (url_id, file_name, file_type, file_size, extracted_text, last_processed, process_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (
        url_id,
        file_name,
        file_type,
        file_size,
        extracted_text,
        datetime.now(),
        "processed"
    ))
    file_id = cursor.lastrowid

    # content_chunks
    chunks = chunk_text(extracted_text)
    for idx, chunk in enumerate(chunks):
        cursor.execute("""
            INSERT INTO content_chunks (source_type, source_id, chunk_text, chunk_index, token_count)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            "file",
            file_id,
            chunk,
            idx,
            token_count(chunk)
        ))

    conn.commit()
    cursor.close()
    conn.close()
