from unittest.mock import MagicMock, patch

from data_collector.persistence import file_storage


def test_save_to_database_new_file_inserts_and_chunks():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), None]
    mock_cursor.lastrowid = 20

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.persistence.file_storage.get_connection", return_value=mock_conn):
        with patch("data_collector.persistence.file_storage.chunk_text", return_value=["a", "b"]):
            with patch("data_collector.persistence.file_storage.token_count", side_effect=[1, 1]):
                ok = file_storage.save_to_database(
                    url="https://x/file.pdf",
                    file_name="file.pdf",
                    file_type=".pdf",
                    file_size=100,
                    extracted_text="alpha beta",
                )

    assert ok is True
    assert mock_conn.commit.called


def test_save_to_database_existing_unchanged_returns_early():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), (30, "same")]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.persistence.file_storage.get_connection", return_value=mock_conn):
        ok = file_storage.save_to_database(
            url="https://x/file.pdf",
            file_name="file.pdf",
            file_type=".pdf",
            file_size=100,
            extracted_text="same",
        )

    assert ok is True
    assert mock_conn.commit.called


def test_save_to_database_existing_changed_updates_and_rechunks():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [(10,), (30, "old")]

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.persistence.file_storage.get_connection", return_value=mock_conn):
        with patch("data_collector.persistence.file_storage.chunk_text", return_value=["new"]):
            with patch("data_collector.persistence.file_storage.token_count", return_value=1):
                ok = file_storage.save_to_database(
                    url="https://x/file.pdf",
                    file_name="file.pdf",
                    file_type=".pdf",
                    file_size=100,
                    extracted_text="new",
                )

    assert ok is True
    assert mock_conn.commit.called


def test_save_to_database_exception_rolls_back():
    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = Exception("db")

    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("data_collector.persistence.file_storage.get_connection", return_value=mock_conn):
        ok = file_storage.save_to_database(
            url="https://x/file.pdf",
            file_name="file.pdf",
            file_type=".pdf",
            file_size=100,
            extracted_text="x",
        )

    assert ok is False
    assert mock_conn.rollback.called
