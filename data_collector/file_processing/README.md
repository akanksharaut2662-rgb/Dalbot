# data_collector/file_processing

**Purpose**: Handles downloading, extracting, cleaning, and chunking document files.

**Files**:
- `__init__.py`: Package marker.
- `chunker.py`: Splits text into word-based chunks for database storage.
- `cleaner.py`: Cleans extracted text by removing excess whitespace/formatting.
- `downloader.py`: Downloads files securely from external URLs to local disk.
- `extractor.py`: Extracts plain text from various document formats (PDFs, DOCX).
