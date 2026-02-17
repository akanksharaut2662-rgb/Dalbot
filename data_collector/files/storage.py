# data_collector/files/storage.py
from datetime import datetime
from database.connection import get_connection
from data_collector.files.chunker import chunk_text, token_count

def save_to_database(url, file_name, file_type, file_size, extracted_text):
    """
    Save or update file in database with incremental update support
    """
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Step 1: Insert or update URL
        cursor.execute("""
            INSERT INTO urls (url, content_type, http_status, is_active, last_checked)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                content_type = %s,
                http_status = %s,
                is_active = %s,
                last_checked = %s
        """, (url, "file", 200, True, datetime.now(), "file", 200, True, datetime.now()))

        # Get url_id
        cursor.execute("SELECT url_id FROM urls WHERE url = %s", (url,))
        url_id = cursor.fetchone()[0]

        # Step 2: Check if file already exists
        cursor.execute("SELECT file_id, extracted_text FROM files WHERE url_id = %s", (url_id,))
        existing = cursor.fetchone()

        if existing:
            # File exists - check if content changed
            file_id, old_text = existing
            
            if old_text != extracted_text:
                # Content changed - update it
                print(f"[UPDATE] Content changed for: {file_name}")
                
                cursor.execute("""
                    UPDATE files 
                    SET file_name = %s,
                        file_type = %s,
                        file_size = %s,
                        extracted_text = %s,
                        last_processed = %s,
                        process_status = %s
                    WHERE file_id = %s
                """, (file_name, file_type, file_size, extracted_text, datetime.now(), "processed", file_id))
                
                # Delete old chunks
                cursor.execute("DELETE FROM content_chunks WHERE source_type = %s AND source_id = %s", 
                             ("file", file_id))
            else:
                # Content unchanged - just update timestamp
                print(f"[SKIP] No changes for: {file_name}")
                cursor.execute("""
                    UPDATE files 
                    SET last_processed = %s
                    WHERE file_id = %s
                """, (datetime.now(), file_id))
                
                conn.commit()
                cursor.close()
                conn.close()
                return True  # Skip chunking if unchanged
        else:
            # New file - insert it
            print(f"[NEW] Inserting new file: {file_name}")
            
            cursor.execute("""
                INSERT INTO files (url_id, file_name, file_type, file_size, extracted_text, last_processed, process_status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (url_id, file_name, file_type, file_size, extracted_text, datetime.now(), "processed"))
            
            file_id = cursor.lastrowid

        # Step 3: Create and insert content chunks (for new or updated files)
        if extracted_text and len(extracted_text.strip()) > 0:
            chunks = chunk_text(extracted_text)
            for idx, chunk in enumerate(chunks):
                cursor.execute("""
                    INSERT INTO content_chunks (source_type, source_id, chunk_text, chunk_index, token_count)
                    VALUES (%s, %s, %s, %s, %s)
                """, ("file", file_id, chunk, idx, token_count(chunk)))
            
            print(f"[CHUNKS] Created {len(chunks)} chunks for: {file_name}")

        conn.commit()
        return True
        
    except Exception as e:
        print(f"[ERROR] DB operation failed for {url}: {e}")
        conn.rollback()
        return False
        
    finally:
        cursor.close()
        conn.close()
