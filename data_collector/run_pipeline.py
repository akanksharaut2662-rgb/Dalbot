# data_collector/run_pipeline.py
import json
from pathlib import Path
from data_collector.pipelines.file_pipeline import process


# Paths
BASE_DIR = Path(__file__).resolve().parent
FILES_JSON = BASE_DIR / "output" / "files" / "all_unique_file_links.json"

def main():
    if not FILES_JSON.exists():
        print(f"[ERROR] JSON file not found: {FILES_JSON}")
        return

    with open(FILES_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    files = data.get("files", [])
    if not files:
        print("[INFO] No files found to process.")
        return

    print(f"[INFO] Total files found: {len(files)}")

    for i, file_obj in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}] Processing {file_obj['file_url']}")
        try:
            process(file_obj)
        except Exception as e:
            print(f"[ERROR] Failed to process {file_obj['file_url']}: {e}")

    print("\n[INFO] ALL FILES PROCESSED SUCCESSFULLY ✅")

if __name__ == "__main__":
    main()
