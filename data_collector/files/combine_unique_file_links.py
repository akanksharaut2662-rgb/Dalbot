"""
combine_unique_file_links.py
- Combines all per-scope file link JSONs into a single JSON with unique file URLs
- Saves as 'all_unique_file_links.json' in the same output folder
"""

import json
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent      # data_collector/files/
OUTPUT_DIR = BASE_DIR.parent / "output" / "files"  # ../output/files/

COMBINED_FILENAME = OUTPUT_DIR / "all_unique_file_links.json"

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
    json_files = [f for f in OUTPUT_DIR.glob("*_file_links.json") if f.name != COMBINED_FILENAME.name]

    print(f"[INFO] Found {len(json_files)} per-scope file JSONs to combine.")

    for file_json in json_files:
        print(f"[INFO] Processing: {file_json.name}")
        links = load_file_links(file_json)
        for f in links:
            all_files[f["file_url"]] = f   # Use URL as unique key

    combined_list = list(all_files.values())
    print(f"[INFO] Total unique file links combined: {len(combined_list)}")

    # Save combined JSON
    COMBINED_FILENAME.parent.mkdir(parents=True, exist_ok=True)
    with open(COMBINED_FILENAME, "w", encoding="utf-8") as f:
        json.dump({
            "scraped_at": None,  # optional timestamp, or use datetime.now().isoformat()
            "total_files": len(combined_list),
            "files": combined_list
        }, f, indent=2, ensure_ascii=False)

    print(f"[SUCCESS] Combined unique file links saved to: {COMBINED_FILENAME}")

if __name__ == "__main__":
    combine_unique_file_links()
