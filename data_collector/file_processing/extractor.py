# data_collector/file_processing/extractor.py
from pathlib import Path

import docx
import pdfplumber


def extract_text(file_path: Path) -> str:
    text = ""
    if file_path.suffix.lower() == ".pdf":
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                if page.extract_text():
                    text += page.extract_text() + "\n"
    elif file_path.suffix.lower() == ".docx":
        doc = docx.Document(file_path)
        text = "\n".join([p.text for p in doc.paragraphs])
    else:
        print(f"[SKIP] Unsupported file type: {file_path.suffix}")
    return text.strip()
