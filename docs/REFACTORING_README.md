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

---

## Refactoring 2: Feature Concentration In test/unit/data_collector

### 1. What The Report Found
Design analysis reported a Feature Concentration smell in `test/unit/data_collector`.

- Smell: Feature concentration
- Independent concern groups found in one component:
  - `test_pipeline_unit`
  - `test_file_utils_unit`
  - `test_site_crawler_unit`
  - `test_content_storage_unit`
  - `test_storage_unit`
  - `test_combine_unique_links_unit`
- Cohesion metric: `LCC = 1.0` (very low cohesion)

This indicated the test component grouped multiple responsibilities (crawler, processing, persistence, link management, pipeline) in one flat folder.

### 2. What We Did To Solve It
We restructured the flat test folder into concern-focused subfolders and renamed files for consistency with the refactored modules.

### New structure
- `test/unit/data_collector/crawler`
  - `test_site_crawler.py`
- `test/unit/data_collector/persistence`
  - `test_file_storage.py`
  - `test_page_storage.py`
- `test/unit/data_collector/pipelines`
  - `test_pipeline.py`
- `test/unit/data_collector/processing`
  - `test_file_utils.py`
  - `test_link_management.py`

### Integration updates
- Kept all test logic unchanged; this was a structural refactor by concern.
- Updated test file names and locations to match module-focused boundaries.
- Confirmed pytest discovery works from the new directory layout.

### Validation
- Data collector unit test suite passed after refactor: `34 passed`.

### 3. Justification
This refactor is justified because it directly addresses the reported test-component concentration smell and improves maintainability of the test architecture.

- Higher cohesion: each test folder now targets one architectural concern.
- Lower cognitive load: developers can find related tests faster.
- Better scalability: new tests can be added under the correct concern without reintroducing a mixed component.
- Behavior preserved: only test placement/naming changed; assertions and coverage intent remain the same.
