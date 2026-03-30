
from ..file_processing.downloader import download
from ..file_processing.extractor import extract_text
from ..file_processing.cleaner import clean_text
from ..persistence.file_storage import save_to_database

from pathlib import Path


MIN_CONTENT_LENGTH = 100

def process(file_obj):
    url = file_obj["file_url"]
    local_path = download(url)
    if not local_path or not Path(local_path).exists():
        return

    extracted_text = extract_text(local_path)
    extracted_text = clean_text(extracted_text)

    if len(extracted_text) < MIN_CONTENT_LENGTH:
        print(f"[SKIP] Too little content in {url}")
        return

    file_size = local_path.stat().st_size

    save_kwargs = {
        "url": url,
        "file_name": local_path.name,
        "file_type": local_path.suffix,
        "file_size": file_size,
        "extracted_text": extracted_text,
    }
    save_to_database(**save_kwargs)
    print(f"[DONE] Processed {url}")
