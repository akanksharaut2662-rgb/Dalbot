# Data Collector Refactoring Records

## Refactoring 1: Feature Concentration In data_collector/files

### 1. What The Report Found
Design analysis reported a Feature Concentration smell in `data_collector/files`.

- Smell: Feature concentration
- Independent concern groups found in one component:
  - `combine_unique_file_links`
  - `content_storage`
  - `cleaner`
  - `storage`
  - `chunker`
  - `extractor`
  - `downloader`
- Cohesion metric: `LCC = 1.0` (very low cohesion)

This indicates one component was handling multiple architectural responsibilities instead of one focused concern.

### 2. What We Did To Solve It
We split the old mixed `data_collector/files` component into concern-focused packages.

### New structure
- `data_collector/file_processing`
  - `downloader.py`
  - `extractor.py`
  - `cleaner.py`
  - `chunker.py`
- `data_collector/persistence`
  - `file_storage.py`
  - `page_storage.py`
- `data_collector/link_management`
  - `unique_file_links.py`

### Integration updates
- Updated API imports in `api/crawler_api.py`
- Updated script imports in `scripts/import_json_and_chunk_pages.py`
- Updated unit test imports and patch targets:
  - `test/unit/data_collector/test_file_utils_unit.py`
  - `test/unit/data_collector/test_storage_unit.py`
  - `test/unit/data_collector/test_content_storage_unit.py`
  - `test/unit/data_collector/test_combine_unique_links_unit.py`

### Validation
- Focused unit tests passed after refactor: `20 passed`

### 3. Justification
This refactor is justified because it directly addresses the reported smell and improves architecture quality.

- Higher cohesion: related responsibilities are grouped together.
- Lower coupling: callers depend on explicit concern packages instead of a mixed utility package.
- Better maintainability: changes in persistence no longer impact downloading/extraction modules.
- Better testability: each concern can be tested in isolation.
- Behavior preserved: logic was moved with import-path updates, then validated with unit tests.
