from unittest.mock import MagicMock, patch

from rag import embeddings_service as embeddings
import pytest

EMBEDDING_VEC = [0.1, 0.2]

@pytest.mark.unit
def test_empty_text_none():
    # test_empty_text_none
    assert embeddings.get_embedding("") is None
    assert embeddings.get_embedding("   ") is None

@pytest.mark.unit
def test_success_uses_model():
    # test_success_uses_model
    fake_vec = MagicMock()
    fake_vec.tolist.return_value = EMBEDDING_VEC
    fake_model = MagicMock()
    fake_model.encode.return_value = fake_vec

    with patch("rag.embeddings_service._get_local_model", return_value=fake_model):
        result = embeddings.get_embedding("hello world")

    assert result == EMBEDDING_VEC

@pytest.mark.unit
def test_exception_returns_none():
    with patch("rag.embeddings_service._get_local_model", side_effect=Exception("no model")):
        assert embeddings.get_embedding("hello") is None

@pytest.mark.unit
class TestEmbeddingEnvironment:

    def test_import_paths(self):
        with patch("builtins.__import__", side_effect=ImportError):
            assert embeddings.embeddings_available() is False

@pytest.mark.unit
class TestEmbeddingLazyLoading:

    def test_lazy_loading(self, monkeypatch):
        class FakeSentenceTransformer:
            def __init__(self, name):
                self.name = name

        monkeypatch.setattr(embeddings, "_local_model", None)

        with patch("sentence_transformers.SentenceTransformer", FakeSentenceTransformer):
            model1 = embeddings._get_local_model()
            model2 = embeddings._get_local_model()

        assert model1 is model2
        assert model1.name == embeddings.LOCAL_MODEL
