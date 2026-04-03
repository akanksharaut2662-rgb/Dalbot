from unittest.mock import MagicMock, patch

from data_collector.persistence import file_storage
import pytest

FILE_STORAGE_PATH = "data_collector.persistence.file_storage"
EXISTING_URL_ID = 10
NEW_FILE_ID = 20
EXISTING_FILE_ID = 30
FILE_SIZE_BYTES = 100

@pytest.mark.unit
def test_save_new_file_chunks():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(EXISTING_URL_ID,), None]
    mock_cursor.lastrowid = NEW_FILE_ID

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{FILE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        with patch(f"{FILE_STORAGE_PATH}.chunk_text", return_value=["a", "b"]):
            with patch(
                f"{FILE_STORAGE_PATH}.token_count",
                side_effect=[1, 1],
            ):
                save_args = {
                    "url": "https://x/file.pdf",
                    "file_name": "file.pdf",
                    "file_type": ".pdf",
                    "file_size": FILE_SIZE_BYTES,
                    "extracted_text": "alpha beta",
                }
                ok = file_storage.save_to_database(**save_args)

    assert ok is True
    assert mock_conn.commit.called

@pytest.mark.unit
def test_save_existing_unchanged():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [
        (EXISTING_URL_ID,),
        (EXISTING_FILE_ID, "same"),
    ]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{FILE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        save_args = {
            "url": "https://x/file.pdf",
            "file_name": "file.pdf",
            "file_type": ".pdf",
            "file_size": FILE_SIZE_BYTES,
            "extracted_text": "same",
        }
        ok = file_storage.save_to_database(**save_args)

    assert ok is True
    assert mock_conn.commit.called

@pytest.mark.unit
def test_save_existing_rechunks():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [
        (EXISTING_URL_ID,),
        (EXISTING_FILE_ID, "old"),
    ]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{FILE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        with patch(f"{FILE_STORAGE_PATH}.chunk_text", return_value=["new"]):
            with patch(f"{FILE_STORAGE_PATH}.token_count", return_value=1):
                save_args = {
                    "url": "https://x/file.pdf",
                    "file_name": "file.pdf",
                    "file_type": ".pdf",
                    "file_size": FILE_SIZE_BYTES,
                    "extracted_text": "new",
                }
                ok = file_storage.save_to_database(**save_args)

    assert ok is True
    assert mock_conn.commit.called

@pytest.mark.unit
def test_save_exception_rollback():
    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = Exception("db")

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch(f"{FILE_STORAGE_PATH}.get_connection", return_value=mock_conn):
        save_args = {
            "url": "https://x/file.pdf",
            "file_name": "file.pdf",
            "file_type": ".pdf",
            "file_size": FILE_SIZE_BYTES,
            "extracted_text": "x",
        }
        ok = file_storage.save_to_database(**save_args)

    assert ok is False
    assert mock_conn.rollback.called
