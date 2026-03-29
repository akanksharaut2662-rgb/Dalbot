from unittest.mock import MagicMock, patch

from rag import embeddings_service as embeddings


def test_get_embedding_empty_text_returns_none():
    assert embeddings.get_embedding("") is None
    assert embeddings.get_embedding("   ") is None


def test_get_embedding_success_uses_model_and_tolist():
    fake_vec = MagicMock()
    fake_vec.tolist.return_value = [0.1, 0.2]
    fake_model = MagicMock()
    fake_model.encode.return_value = fake_vec

    with patch("rag.embeddings_service._get_local_model", return_value=fake_model):
        result = embeddings.get_embedding("hello world")

    assert result == [0.1, 0.2]


def test_get_embedding_exception_returns_none():
    with patch("rag.embeddings_service._get_local_model", side_effect=Exception("no model")):
        assert embeddings.get_embedding("hello") is None


def test_embeddings_available_import_paths():
    with patch("builtins.__import__", side_effect=ImportError):
        assert embeddings.embeddings_available() is False


def test_get_local_model_lazy_loading(monkeypatch):
    class FakeSentenceTransformer:
        def __init__(self, name):
            self.name = name

    monkeypatch.setattr(embeddings, "_local_model", None)

    with patch("sentence_transformers.SentenceTransformer", FakeSentenceTransformer):
        model1 = embeddings._get_local_model()
        model2 = embeddings._get_local_model()

    assert model1 is model2
    assert model1.name == embeddings.LOCAL_MODEL
