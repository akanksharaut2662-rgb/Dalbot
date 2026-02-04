import json

from config import OUTPUT_DIR, OUTPUT_FILENAME
from dev_links import URLS as links
from webscrapper import webscrapper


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


if __name__ == "__main__":
    main()
