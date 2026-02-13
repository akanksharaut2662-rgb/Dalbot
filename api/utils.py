from database.connection import get_connection
from datetime import datetime

CHUNK_SIZE = 1000

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE):
    chunks = []
    index = 0
    while text:
        chunk = text[:chunk_size]
        text = text[chunk_size:]
        chunks.append({
            "chunk_index": index,
            "chunk_text": chunk,
            "token_count": len(chunk.split())
        })
        index += 1
    return chunks

def save_file_to_db(file_data):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Insert into urls
        cursor.execute(
            "INSERT INTO urls (url, content_type, http_status) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE is_active=TRUE",
            (file_data['url'], "file", 200)
        )
        cursor.execute("SELECT url_id FROM urls WHERE url=%s", (file_data['url'],))
        url_id = cursor.fetchone()[0]

        # Insert into files
        cursor.execute(
            """INSERT INTO files (url_id, file_name, file_type, file_size, extracted_text, last_processed, process_status)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE extracted_text=%s, last_processed=%s, process_status=%s""",
            (
                url_id,
                file_data['file_name'],
                file_data['file_type'],
                file_data['file_size'],
                file_data['extracted_text'],
                datetime.now(),
                "processed",
                file_data['extracted_text'],
                datetime.now(),
                "processed"
            )
        )

        # Get file_id
        cursor.execute("SELECT file_id FROM files WHERE url_id=%s", (url_id,))
        file_id = cursor.fetchone()[0]

        # Insert content chunks
        for chunk in file_data['chunks']:
            cursor.execute(
                """INSERT INTO content_chunks (source_type, source_id, chunk_text, chunk_index, token_count)
                   VALUES (%s, %s, %s, %s, %s)""",
                ("file", file_id, chunk['chunk_text'], chunk['chunk_index'], chunk['token_count'])
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"[ERROR] DB insert failed for {file_data['url']}: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()
