# data_collector

**Purpose**: Web crawling and file processing pipeline for Dalhousie's website.

**Files & Directories**:
- `run_pipeline.py`: Orchestrates the main data collection pipeline script.
- `config/`: Download settings (directory, timeout, supported extensions).
- `crawler/`: Web scraping scripts for gathering links and page content.
- `file_processing/`: Downloader, extractor, cleaner, and chunker modules for documents.
- `link_management/`: Deduplication of discovered file links.
- `output/`: Crawler output (JSON files for pages and file links per scope).
- `persistence/`: Database storage logic for pages and files.
- `pipelines/`: Higher-level orchestration for file processing.
- `src/`: Legacy unified crawler script (`Unified_crawler.py`).
