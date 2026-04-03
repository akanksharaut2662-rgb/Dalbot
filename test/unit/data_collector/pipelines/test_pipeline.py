import json
from pathlib import Path
from unittest.mock import patch

from data_collector.pipelines import file_pipeline
from data_collector import run_pipeline
import pytest

MIN_LONG_TEXT_WORDS = 120
EXPECTED_FILE_SIZE = 5

@pytest.mark.unit
def test_process_download_fails():
    with patch("data_collector.pipelines.file_pipeline.download", return_value=None):
        with patch("data_collector.pipelines.file_pipeline.extract_text") as extract_mock:
            file_pipeline.process({"file_url": "https://example.com/a.pdf"})

    extract_mock.assert_not_called()

@pytest.mark.unit
def test_process_path_missing(tmp_path):
    missing = tmp_path / "missing.pdf"

    with patch("data_collector.pipelines.file_pipeline.download", return_value=missing):
        with patch("data_collector.pipelines.file_pipeline.extract_text") as extract_mock:
            file_pipeline.process({"file_url": "https://example.com/a.pdf"})

    extract_mock.assert_not_called()

@pytest.mark.unit
def test_process_skips_short_text(tmp_path):
    local_file = tmp_path / "a.pdf"
    local_file.write_bytes(b"x")

    with patch("data_collector.pipelines.file_pipeline.download", return_value=local_file):
        with patch("data_collector.pipelines.file_pipeline.extract_text", return_value="short text"):
            with patch("data_collector.pipelines.file_pipeline.clean_text", return_value="short text"):
                with patch("data_collector.pipelines.file_pipeline.save_to_database") as save_mock:
                    file_pipeline.process({"file_url": "https://example.com/a.pdf"})

    save_mock.assert_not_called()

@pytest.mark.unit
def test_process_saves_to_database(tmp_path):
    local_file = tmp_path / "a.pdf"
    local_file.write_bytes(b"x" * EXPECTED_FILE_SIZE)
    long_text = "word " * MIN_LONG_TEXT_WORDS

    with patch("data_collector.pipelines.file_pipeline.download", return_value=local_file):
        with patch("data_collector.pipelines.file_pipeline.extract_text", return_value=long_text):
            with patch("data_collector.pipelines.file_pipeline.clean_text", return_value=long_text):
                with patch("data_collector.pipelines.file_pipeline.save_to_database") as save_mock:
                    file_pipeline.process({"file_url": "https://example.com/a.pdf"})

    kwargs = save_mock.call_args.kwargs
    assert kwargs["url"] == "https://example.com/a.pdf"
    assert kwargs["file_name"] == "a.pdf"
    assert kwargs["file_type"] == ".pdf"
    assert kwargs["file_size"] == EXPECTED_FILE_SIZE

@pytest.mark.unit
def test_main_missing_json(monkeypatch, capsys, tmp_path):
    missing_json = tmp_path / "not_found.json"
    monkeypatch.setattr(run_pipeline, "FILES_JSON", missing_json)

    run_pipeline.main()
    out = capsys.readouterr().out

    assert "JSON file not found" in out

@pytest.mark.unit
def test_main_empty_files(monkeypatch, tmp_path, capsys):
    data_file = tmp_path / "files.json"
    data_file.write_text(json.dumps({"files": []}), encoding="utf-8")
    monkeypatch.setattr(run_pipeline, "FILES_JSON", data_file)

    run_pipeline.main()
    out = capsys.readouterr().out

    assert "No files found" in out

@pytest.mark.unit
def test_main_processes_continue(monkeypatch, tmp_path, capsys):
    data_file = tmp_path / "files.json"
    payload = {
        "files": [
            {"file_url": "https://example.com/1.pdf"},
            {"file_url": "https://example.com/2.pdf"},
        ]
    }
    data_file.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(run_pipeline, "FILES_JSON", data_file)

    calls = []

    def fake_process(file_obj):
        calls.append(file_obj["file_url"])
        if file_obj["file_url"].endswith("2.pdf"):
            raise RuntimeError("boom")

    monkeypatch.setattr(run_pipeline, "process", fake_process)

    run_pipeline.main()
    out = capsys.readouterr().out

    assert calls == ["https://example.com/1.pdf", "https://example.com/2.pdf"]
    assert "Failed to process" in out
    assert "ALL FILES PROCESSED SUCCESSFULLY" in out
