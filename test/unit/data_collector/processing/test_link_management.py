import json
from pathlib import Path
from unittest.mock import patch

from data_collector.link_management import unique_file_links as combiner
import pytest

EXPECTED_TOTAL_FILES = 2

@pytest.mark.unit
def test_load_file_links_ok_fail(tmp_path):
    file_ok = tmp_path / "ok.json"
    file_ok.write_text(
        json.dumps({"files": [{"file_url": "https://x/a.pdf"}]}),
        encoding="utf-8",
    )

    assert len(combiner.load_file_links(file_ok)) == 1
    assert combiner.load_file_links(tmp_path / "missing.json") == []

@pytest.mark.unit
def test_combine_unique_file_links(tmp_path):
    f1 = tmp_path / "programs_file_links.json"
    f2 = tmp_path / "admin_file_links.json"
    f1_payload = {
        "files": [
            {
                "file_url": "https://x/a.pdf",
                "source_page": "s1",
                "file_type": ".pdf",
                "discovered_at": "t",
            }
        ]
    }
    f2_payload = {
        "files": [
            {
                "file_url": "https://x/a.pdf",
                "source_page": "s2",
                "file_type": ".pdf",
                "discovered_at": "t",
            },
            {
                "file_url": "https://x/b.docx",
                "source_page": "s3",
                "file_type": ".docx",
                "discovered_at": "t",
            },
        ]
    }
    f1.write_text(
        json.dumps(f1_payload),
        encoding="utf-8",
    )
    f2.write_text(
        json.dumps(f2_payload),
        encoding="utf-8",
    )

    combined = tmp_path / "all_unique_file_links.json"

    with patch.object(combiner, "OUTPUT_DIR", tmp_path):
        with patch.object(combiner, "COMBINED_FILENAME", combined):
            combiner.combine_unique_file_links()

    saved = json.loads(combined.read_text(encoding="utf-8"))
    assert saved["total_files"] == EXPECTED_TOTAL_FILES
    urls = {x["file_url"] for x in saved["files"]}
    assert urls == {"https://x/a.pdf", "https://x/b.docx"}
