import json
from unittest.mock import MagicMock, patch

from agent import semantic_search


def test_keyword_score_phrase_bonus_and_empty_query():
    assert semantic_search._keyword_score("", "some text") == 0.0
    score = semantic_search._keyword_score("software development", "Best software development program")
    assert score > 0.5


def test_cosine_similarity_valid_and_invalid_vectors():
    assert semantic_search._cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert semantic_search._cosine_similarity([], [1.0]) == 0.0
    assert semantic_search._cosine_similarity([1.0], [1.0, 2.0]) == 0.0


def test_infer_category_branches():
    assert semantic_search._infer_category("https://x/admissions/apply") == "Admissions"
    assert semantic_search._infer_category("https://x/academics/programs") == "Programs"
    assert semantic_search._infer_category("https://x/tuition/fees") == "Fees"
    assert semantic_search._infer_category("https://x/housing/residence") == "Housing"
    assert semantic_search._infer_category("https://x/scholarship/award") == "Scholarships"
    assert semantic_search._infer_category("https://x/graduate/studies") == "Graduate Studies"
    assert semantic_search._infer_category("https://x/campus/map") == "Campus"
    assert semantic_search._infer_category("https://x/other") == "General"


def test_get_sources_with_urls_builds_mapping():
    mock_cursor = MagicMock()
    mock_cursor.fetchall.side_effect = [
        [{"id": 1, "url": "https://x/admissions", "title": "Admissions", "typ": "page"}],
        [{"id": 2, "url": "https://x/file.pdf", "title": "Guide.pdf", "typ": "file"}],
    ]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("agent.semantic_search.get_connection", return_value=mock_conn):
        sources = semantic_search.get_sources_with_urls()

    assert ("page", 1) in sources
    assert sources[("page", 1)]["category"] == "Admissions"
    assert ("file", 2) in sources
    assert sources[("file", 2)]["title"] == "Guide.pdf"


def test_vector_search_import_error_returns_empty():
    with patch("builtins.__import__", side_effect=ImportError):
        result = semantic_search._vector_search("q", 5, None, {})
    assert result == []


def test_vector_search_with_embeddings_and_filters():
    sources = {
        ("page", 1): {
            "url": "https://x/admissions",
            "title": "Admissions",
            "category": "Admissions",
        }
    }

    rows = [
        {
            "chunk_id": 1,
            "source_type": "page",
            "source_id": 1,
            "chunk_text": "admissions details",
            "embedding_json": json.dumps([1.0, 0.0]),
        },
        {
            "chunk_id": 2,
            "source_type": "page",
            "source_id": 1,
            "chunk_text": "bad embedding",
            "embedding_json": "not-json",
        },
    ]

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("agent.embeddings.embeddings_available", return_value=True):
        with patch("agent.embeddings.get_embedding", return_value=[1.0, 0.0]):
            with patch("agent.semantic_search.get_connection", return_value=mock_conn):
                result = semantic_search._vector_search("admissions", 5, "Admissions", sources)

    assert len(result) == 1
    assert result[0]["url"] == "https://x/admissions"
    assert result[0]["score"] == 1.0


def test_search_keyword_fallback_and_source_type_boost():
    sources = {
        ("page", 1): {
            "url": "https://x/programs/cs",
            "title": "CS Program",
            "category": "Programs",
        },
        ("file", 2): {
            "url": "https://x/file.pdf",
            "title": "Handbook",
            "category": "Programs",
        },
    }

    rows = [
        {"chunk_id": 1, "source_type": "page", "source_id": 1, "chunk_text": "program degree study course"},
        {"chunk_id": 2, "source_type": "file", "source_id": 2, "chunk_text": "program study"},
    ]

    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    with patch("agent.semantic_search.get_sources_with_urls", return_value=sources):
        with patch("agent.semantic_search._vector_search", return_value=[]):
            with patch("agent.semantic_search.get_connection", return_value=mock_conn):
                results = semantic_search.search("program degree", top_k=2, category_filter="Programs")

    assert len(results) >= 1
    assert results[0]["source_type"] in {"page", "file"}
    assert all(r["category"] == "Programs" for r in results)


def test_search_returns_vector_results_when_available():
    vector_results = [{"chunk_text": "x", "url": "u", "title": "t", "category": "General", "source_type": "file", "score": 0.9}]

    with patch("agent.semantic_search.get_sources_with_urls", return_value={}):
        with patch("agent.semantic_search._vector_search", return_value=vector_results):
            results = semantic_search.search("query")

    assert results == vector_results
