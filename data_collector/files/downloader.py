# data_collector/files/downloader.py
import os
import requests
from pathlib import Path

# Configuration (hardcoded instead of importing from settings)
BASE_DIR = Path(__file__).resolve().parents[2]
DOWNLOAD_DIR = BASE_DIR / "data_collector" / "output" / "downloads"
REQUEST_TIMEOUT = 30
SUPPORTED_EXT = ['.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx']

# Create download directory if it doesn't exist
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
def download(url: str) -> Path:
    """
    Download a file from a URL and save to DOWNLOAD_DIR.
    Returns the local file path.
    """
    file_name = os.path.basename(url.split("?")[0])
    local_path = DOWNLOAD_DIR / file_name

    if local_path.exists():
        print(f"[CACHE] Already downloaded: {file_name}")
        return local_path

    try:
        print(f"[DOWNLOAD] {url}")
        r = requests.get(url, timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
        with open(local_path, "wb") as f:
            f.write(r.content)
        return local_path
    except Exception as e:
        print(f"[ERROR] Failed to download {url}: {e}")
        return None
