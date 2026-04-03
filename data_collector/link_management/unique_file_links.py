"""
Combine per-scope file link JSON files into one unique file-link list.
"""

import json
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR.parent / "output" / "files"

COMBINED_FILENAME = OUTPUT_DIR / "all_unique_file_links.json"


def _iter_scope_file_jsons():
    for file_path in OUTPUT_DIR.glob("*_file_links.json"):
        if file_path.name != COMBINED_FILENAME.name:
            yield file_path


def _build_combined_payload(combined_list):
    return {
        "scraped_at": None,
        "total_files": len(combined_list),
        "files": combined_list,
    }


def load_file_links(file_path: Path):
    """Load file links from a JSON file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("files", [])
    except Exception as e:
        print(f"[WARN] Could not load {file_path}: {e}")
        return []


def combine_unique_file_links():
    """Combine all per-scope file link JSONs into a single unique list."""
    all_files = {}
    json_files = list(_iter_scope_file_jsons())

    file_count = len(json_files)
    print(f"[INFO] Found {file_count} per-scope file JSONs to combine.")

    for file_json in json_files:
        print(f"[INFO] Processing: {file_json.name}")
        links = load_file_links(file_json)
        for f in links:
            all_files[f["file_url"]] = f

    combined_list = list(all_files.values())
    print(f"[INFO] Total unique file links combined: {len(combined_list)}")

    COMBINED_FILENAME.parent.mkdir(parents=True, exist_ok=True)
    payload = _build_combined_payload(combined_list)
    with open(COMBINED_FILENAME, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    output_path = str(COMBINED_FILENAME)
    print(f"[SUCCESS] Combined unique file links saved to: {output_path}")


if __name__ == "__main__":
    combine_unique_file_links()
