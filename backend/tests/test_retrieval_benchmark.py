import pytest

from app.services.retrieval_benchmark_service import (
    calculate_retrieval_metrics
)


def test_retrieval_metrics_success():

    retrieved_ids = ["A", "B", "C", "D", "E"]
    relevant_ids = ["B", "D"]

    result = calculate_retrieval_metrics(
        retrieved_ids=retrieved_ids,
        relevant_ids=relevant_ids,
        k=5
    )

    assert result["precision_at_k"] == 0.4
    assert result["recall_at_k"] == 1.0
    assert result["mrr"] == 0.5
    assert result["hit_rate"] == 1.0


def test_retrieval_metrics_no_relevant_chunks_found():

    result = calculate_retrieval_metrics(
        retrieved_ids=["A", "B", "C"],
        relevant_ids=["X", "Y"],
        k=3
    )

    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["mrr"] == 0.0
    assert result["hit_rate"] == 0.0


def test_retrieval_metrics_respects_top_k():

    result = calculate_retrieval_metrics(
        retrieved_ids=["A", "B", "C", "D"],
        relevant_ids=["D"],
        k=2
    )

    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["mrr"] == 0.0


def test_invalid_k_raises_error():

    with pytest.raises(ValueError):
        calculate_retrieval_metrics(
            retrieved_ids=["A"],
            relevant_ids=["A"],
            k=0
        )


def test_empty_relevant_ids_raises_error():

    with pytest.raises(ValueError):
        calculate_retrieval_metrics(
            retrieved_ids=["A"],
            relevant_ids=[],
            k=5
        )