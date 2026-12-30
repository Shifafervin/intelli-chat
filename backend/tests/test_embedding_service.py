from app.services import embedding_service
import numpy as np

def test_generate_embeddings_uses_configured_batch_size(monkeypatch):

    class MockModel:

        def encode(self, texts, batch_size, show_progress_bar):
            assert texts == ["First text", "Second text"]
            assert batch_size == 16
            assert show_progress_bar is False

            return np.array([
                [0.1] * 384,
                [0.2] * 384
            ])

    monkeypatch.setattr(
        embedding_service,
        "get_embedding_model",
        lambda: MockModel()
    )

    result = embedding_service.generate_embeddings(
        ["First text", "Second text"],
        batch_size=16
    )

    assert len(result) == 2
    assert len(result[0]) == 384
    assert len(result[1]) == 384

def test_generate_embeddings_with_empty_input(monkeypatch):

    class MockModel:
        def encode(self, texts, batch_size, show_progress_bar):
            assert texts == []
            return np.array([])

    monkeypatch.setattr(
        embedding_service,
        "get_embedding_model",
        lambda: MockModel()
    )

    result = embedding_service.generate_embeddings([])

    assert result == []    