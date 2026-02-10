import json
import os

from dotenv import load_dotenv

from config import OUTPUT_DIR, OUTPUT_FILENAME
from dev_links import URLS as links
from webscrapper import webscrapper

# Load .env from project root first, then data-collector (same as load_to_db / check_connection)
_src_dir = os.path.dirname(os.path.abspath(__file__))
_data_collector = os.path.dirname(_src_dir)
_project_root = os.path.dirname(_data_collector)
load_dotenv(os.path.join(_project_root, ".env"))
load_dotenv(os.path.join(_data_collector, ".env"))


def main():
    print("Data collector starting...")
    results = webscrapper(links)
    out_path = OUTPUT_DIR / OUTPUT_FILENAME
    if results:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(results)} page(s) to {out_path}")
    print("Data collected successfully")
    if results and os.environ.get("LOAD_TO_DB"):
        from load_to_db import save_pages_to_db
        print("Loading into MySQL...")
        save_pages_to_db(results)


if __name__ == "__main__":
    main()
