from unittest.mock import MagicMock, patch

from app_api.core import utils
import pytest

# Magic number constants
TOKEN_COUNT_3 = 3
CHUNK_SIZE = 8
EXPECTED_CHUNKS = 4
FILE_SIZE = 123
TOKEN_ONE = 1
TOKEN_TWO = 2
INDEX_TWO = 2 # dummy data
FETCH_ONE = (11,)
FETCH_TWO = (22,)

@pytest.mark.unit
def test_chunk_text_empty_small():
    assert utils.chunk_text("") == []
    assert utils.chunk_text("a b c", chunk_size=10) == [
        {"chunk_index": 0, "chunk_text": "a b c", "token_count": TOKEN_COUNT_3}
    ]

@pytest.mark.unit
def test_chunk_text_multi():
    text = "one two three four five six"
    chunks = utils.chunk_text(text, chunk_size=CHUNK_SIZE)

    assert len(chunks) == EXPECTED_CHUNKS
    assert chunks[0]["chunk_index"] == 0
    assert chunks[1]["chunk_index"] == 1
    assert chunks[INDEX_TWO]["chunk_index"] == TOKEN_TWO

@pytest.mark.unit
def test_save_file_db_commit():
    file_data = {
        "url": "https://example.com/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": FILE_SIZE,
        "extracted_text": "alpha beta gamma",
        "chunks": [
            {"chunk_text": "alpha", "chunk_index": 0, "token_count": TOKEN_ONE},
            {"chunk_text": "beta gamma", "chunk_index": 1, "token_count": TOKEN_TWO},
        ],
    }

    mock_cursor = MagicMock()
    mock_cursor.fetchone.side_effect = [FETCH_ONE, FETCH_TWO]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("app_api.core.utils.get_connection", return_value=mock_conn):
        result = utils.save_file_to_db(file_data)

    assert result is True
    assert mock_conn.commit.called
    assert not mock_conn.rollback.called
    assert mock_cursor.close.called
    assert mock_conn.close.called

@pytest.mark.unit
def test_save_file_db_rollback():
    file_data = {
        "url": "https://example.com/file.pdf",
        "file_name": "file.pdf",
        "file_type": ".pdf",
        "file_size": FILE_SIZE,
        "extracted_text": "alpha",
        "chunks": [],
    }

    mock_cursor = MagicMock()
    mock_cursor.execute.side_effect = Exception("db failure")
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("app_api.core.utils.get_connection", return_value=mock_conn):
        result = utils.save_file_to_db(file_data)

    assert result is False
    assert mock_conn.rollback.called
    assert mock_cursor.close.called
    assert mock_conn.close.called