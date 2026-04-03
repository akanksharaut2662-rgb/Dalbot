import json
from unittest.mock import MagicMock, patch

from rag import search_service as semantic_search
import pytest


# Score constants
SCORE_ZERO = 0.0
SCORE_ONE = 1.0
SCORE_HALF = 0.5
SCORE_NINE_TENTHS = 0.9

# Magic number constants
PAGE_SOURCE_ID = 1
FILE_SOURCE_ID = 2
EXPECTED_SOURCE_COUNT = 2
EXPECTED_RESULT_COUNT = 2
EXPECTED_VECTOR_RESULT_COUNT = 1
EXPECTED_MIN_RESULTS = 1

@pytest.mark.unit
def test_keyword_score_bonus_empty():
    assert semantic_search.keyword_score("", "some text") == SCORE_ZERO

    score = semantic_search.keyword_score(
        "software development", "Best software development program"
    )
    assert score > SCORE_HALF

@pytest.mark.unit
def test_cosine_similarity():
    assert semantic_search.cosine_similarity([1.0, 0.0], [1.0, 0.0]) == SCORE_ONE
    assert semantic_search.cosine_similarity([], [1.0]) == SCORE_ZERO
    assert semantic_search.cosine_similarity([1.0], [1.0, 2.0]) == SCORE_ZERO

@pytest.mark.unit
def test_infer_category_branches():
    assert semantic_search.infer_category("https://x/admissions/apply") == "Admissions"
    assert semantic_search.infer_category("https://x/academics/programs") == "Programs"
    assert semantic_search.infer_category("https://x/tuition/fees") == "Fees"
    assert semantic_search.infer_category("https://x/housing/residence") == "Housing"
    assert semantic_search.infer_category("https://x/scholarship/award") == "Scholarships"
    assert semantic_search.infer_category("https://x/graduate/studies") == "Graduate Studies"
    assert semantic_search.infer_category("https://x/campus/map") == "Campus"
    assert semantic_search.infer_category("https://x/other") == "General"

@pytest.mark.unit
def test_sources_url_mapping():
    mock_cursor = MagicMock()
    mock_cursor.fetchall.side_effect = [
        [
            {
                "id": PAGE_SOURCE_ID,
                "url": "https://x/admissions",
                "title": "Admissions",
                "typ": "page",
            }
        ],
        [
            {
                "id": FILE_SOURCE_ID,
                "url": "https://x/file.pdf",
                "title": "Guide.pdf",
                "typ": "file",
            }
        ],
    ]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("rag.search_service.get_connection", return_value=mock_conn):
        sources = semantic_search.get_sources_with_urls()

    assert ("page", PAGE_SOURCE_ID) in sources
    assert sources[("page", PAGE_SOURCE_ID)]["category"] == "Admissions"
    assert ("file", FILE_SOURCE_ID) in sources
    assert sources[("file", FILE_SOURCE_ID)]["title"] == "Guide.pdf"

@pytest.mark.unit
def test_vector_search_import_err():
    with patch("builtins.__import__", side_effect=ImportError):
        result = semantic_search._vector_search("q", 5, None, {})
    assert result == []

@pytest.mark.unit
def test_vector_search_with_embed():
    sources = {
        ("page", PAGE_SOURCE_ID): {
            "url": "https://x/admissions",
            "title": "Admissions",
            "category": "Admissions",
        }
    }

    rows = [
        {
            "chunk_id": PAGE_SOURCE_ID,
            "source_type": "page",
            "source_id": PAGE_SOURCE_ID,
            "chunk_text": "admissions details",
            "embedding_json": json.dumps([1.0, 0.0]),
        },
        {
            "chunk_id": FILE_SOURCE_ID,
            "source_type": "page",
            "source_id": PAGE_SOURCE_ID,
            "chunk_text": "bad embedding",
            "embedding_json": "not-json",
        },
    ]

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("rag.search_service.embeddings_available", return_value=True):
        with patch("rag.search_service.get_embedding", return_value=[1.0, 0.0]):
            with patch("rag.search_service.get_connection", return_value=mock_conn):
                result = semantic_search._vector_search(
                    "admissions", 5, "Admissions", sources
                )

    assert len(result) == EXPECTED_VECTOR_RESULT_COUNT
    assert result[0]["url"] == "https://x/admissions"
    assert result[0]["score"] == SCORE_ONE

@pytest.mark.unit
def test_keyword_fallback_type_boost():
    sources = {
        ("page", PAGE_SOURCE_ID): {
            "url": "https://x/programs/cs",
            "title": "CS Program",
            "category": "Programs",
        },
        ("file", FILE_SOURCE_ID): {
            "url": "https://x/file.pdf",
            "title": "Handbook",
            "category": "Programs",
        },
    }

    rows = [
        {
            "chunk_id": PAGE_SOURCE_ID,
            "source_type": "page",
            "source_id": PAGE_SOURCE_ID,
            "chunk_text": "program degree study course",
        },
        {
            "chunk_id": FILE_SOURCE_ID,
            "source_type": "file",
            "source_id": FILE_SOURCE_ID,
            "chunk_text": "program study",
        },
    ]

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("rag.search_service.get_sources_with_urls", return_value=sources):
        with patch("rag.search_service._vector_search", return_value=[]):
            with patch("rag.search_service.get_connection", return_value=mock_conn):
                results = semantic_search.search(
                    "program degree",
                    top_k=EXPECTED_RESULT_COUNT,
                    category_filter="Programs",
                )

    assert len(results) >= EXPECTED_MIN_RESULTS
    assert results[0]["source_type"] in {"page", "file"}
    assert all(r["category"] == "Programs" for r in results)

@pytest.mark.unit
def test_search_returns_vector_res():
    vector_result = {
        "chunk_text": "x",
        "url": "u",
        "title": "t",
        "category": "General",
        "source_type": "file",
        "score": SCORE_NINE_TENTHS,
    }

    vector_results = [vector_result]

    with patch("rag.search_service.get_sources_with_urls", return_value={}):
        with patch("rag.search_service._vector_search", return_value=vector_results):
            results = semantic_search.search("query")

    assert results == vector_results