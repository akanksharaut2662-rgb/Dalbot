from pathlib import Path
from unittest.mock import MagicMock, patch

from data_collector.file_processing import chunker, cleaner, downloader, extractor
import pytest

EXPECTED_TOKEN_COUNT = 5

@pytest.mark.unit   
def test_chunker_and_token_count():
    text = "one two three four five"
    assert chunker.chunk_text(text, chunk_size=2) == [
        "one two",
        "three four",
        "five",
    ]
    assert chunker.token_count(text) == EXPECTED_TOKEN_COUNT

@pytest.mark.unit
def test_clean_text_removes_nulls():
    raw = "  hello\x00   world\n\t test  "
    assert cleaner.clean_text(raw) == "hello world test"

@pytest.mark.unit
def test_downloader_cached_file(tmp_path):
    url = "https://example.com/report.pdf"
    file_path = tmp_path / "report.pdf"
    file_path.write_bytes(b"cached")

    with patch.object(downloader, "DOWNLOAD_DIR", tmp_path):
        with patch("data_collector.file_processing.downloader.requests.get") as mocked_get:
            result = downloader.download(url)

    assert result == file_path
    mocked_get.assert_not_called()

@pytest.mark.unit
def test_downloader_saves_file(tmp_path):
    url = "https://example.com/new.pdf"
    response = MagicMock()
    response.content = b"pdf-bytes"
    response.raise_for_status = MagicMock()

    with patch.object(downloader, "DOWNLOAD_DIR", tmp_path):
        with patch(
            "data_collector.file_processing.downloader.requests.get",
            return_value=response,
        ):
            result = downloader.download(url)

    assert result == tmp_path / "new.pdf"
    assert result.read_bytes() == b"pdf-bytes"

@pytest.mark.unit
def test_downloader_fails_none(tmp_path):
    with patch.object(downloader, "DOWNLOAD_DIR", tmp_path):
        with patch(
            "data_collector.file_processing.downloader.requests.get",
            side_effect=Exception("network"),
        ):
            result = downloader.download("https://example.com/fail.pdf")

    assert result is None

@pytest.mark.unit
def test_extractor_bad_ext_empty(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("ignored", encoding="utf-8")

    assert extractor.extract_text(file_path) == ""

@pytest.mark.unit
def test_extractor_docx_branch(tmp_path):
    file_path = tmp_path / "doc.docx"
    file_path.write_text("placeholder", encoding="utf-8")

    fake_doc = MagicMock()
    fake_doc.paragraphs = [MagicMock(text="Line 1"), MagicMock(text="Line 2")]

    with patch("data_collector.file_processing.extractor.docx.Document", return_value=fake_doc):
        result = extractor.extract_text(file_path)

    assert result == "Line 1\nLine 2"

@pytest.mark.unit
def test_extractor_pdf_branch(tmp_path):
    file_path = tmp_path / "doc.pdf"
    file_path.write_bytes(b"%PDF")

    page1 = MagicMock()
    page1.extract_text.return_value = "Hello"

    page2 = MagicMock()
    page2.extract_text.return_value = "World"

    fake_pdf = MagicMock()
    fake_pdf.pages = [page1, page2]

    mock_open = MagicMock()
    mock_open.return_value.__enter__.return_value = fake_pdf

    with patch("data_collector.file_processing.extractor.pdfplumber.open", mock_open):
        result = extractor.extract_text(file_path)

    assert result == "Hello\nWorld"
