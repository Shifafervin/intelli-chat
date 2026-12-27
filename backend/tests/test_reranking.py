from app.services.reranking_service import rerank_results


class FakeCrossEncoder:
    def predict(self, pairs):
        return [ -0.5, 2.0, 0.2 ]


def test_reranking_filters_irrelevant_chunks(monkeypatch):

    from app.services import reranking_service

    monkeypatch.setattr(
        reranking_service,
        "get_reranking_model",
        lambda: FakeCrossEncoder()
    )

    results = [
        {"chunk_id": "1", "content": "Irrelevant content"},
        {"chunk_id": "2", "content": "Highly relevant content"},
        {"chunk_id": "3", "content": "Relevant content"}
    ]

    reranked = rerank_results(
        query="Test query",
        results=results,
        top_k=5
    )

    assert len(reranked) == 2
    assert reranked[0]["chunk_id"] == "2"
    assert reranked[1]["chunk_id"] == "3"

    assert all(
        result["rerank_score"] >= 0.0
        for result in reranked
    )


def test_reranking_returns_empty_for_empty_input():

    result = rerank_results(
        query="Test query",
        results=[]
    )

    assert result == []


def test_reranking_rejects_invalid_top_k():

    import pytest

    with pytest.raises(ValueError):
        rerank_results(
            query="Test query",
            results=[{"content": "Test"}],
            top_k=0
        )