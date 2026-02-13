# data_collector/config/settings.py

from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent  # points to data_collector/

# Where downloaded files will go
DOWNLOAD_DIR = BASE_DIR / "output" / "downloads"

# HTTP request settings
REQUEST_TIMEOUT = 30

# Supported file types
SUPPORTED_EXT = [".pdf", ".docx"]
