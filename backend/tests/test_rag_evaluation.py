import asyncio
import pytest

from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.services.evaluation_service import rag_evaluation_service


def test_successful_rag_evaluation(monkeypatch):

    faithfulness_mock = AsyncMock(
        return_value=SimpleNamespace(value=0.95)
    )

    context_precision_mock = AsyncMock(
        return_value=SimpleNamespace(value=0.90)
    )

    answer_relevancy_mock = AsyncMock(
        return_value=SimpleNamespace(value=0.92)
    )

    monkeypatch.setattr(
        rag_evaluation_service.faithfulness_metric,
        "ascore",
        faithfulness_mock
    )

    monkeypatch.setattr(
        rag_evaluation_service.context_precision_metric,
        "ascore",
        context_precision_mock
    )

    monkeypatch.setattr(
        rag_evaluation_service.answer_relevancy_metric,
        "ascore",
        answer_relevancy_mock
    )

    result = asyncio.run(
        rag_evaluation_service.evaluate_rag(
            question="What is machine learning?",
            answer="Machine learning allows computers to learn from data.",
            contexts=[
                "Machine learning is a branch of artificial intelligence."
            ]
        )
    )

    assert result["faithfulness"] == 0.95
    assert result["context_precision"] == 0.90
    assert result["answer_relevancy"] == 0.92

    faithfulness_mock.assert_awaited_once()
    context_precision_mock.assert_awaited_once()
    answer_relevancy_mock.assert_awaited_once()


def test_empty_question_raises_error():

    with pytest.raises(ValueError):
        asyncio.run(
            rag_evaluation_service.evaluate_rag(
                question="",
                answer="Machine learning is AI.",
                contexts=["Machine learning context."]
            )
        )


def test_empty_answer_raises_error():

    with pytest.raises(ValueError):
        asyncio.run(
            rag_evaluation_service.evaluate_rag(
                question="What is machine learning?",
                answer="",
                contexts=["Machine learning context."]
            )
        )


def test_empty_contexts_raises_error():

    with pytest.raises(ValueError):
        asyncio.run(
            rag_evaluation_service.evaluate_rag(
                question="What is machine learning?",
                answer="Machine learning is AI.",
                contexts=[]
            )
        )


def test_metric_failure_propagates(monkeypatch):

    faithfulness_mock = AsyncMock(
        side_effect=RuntimeError("Gemini evaluation failed")
    )

    monkeypatch.setattr(
        rag_evaluation_service.faithfulness_metric,
        "ascore",
        faithfulness_mock
    )

    with pytest.raises(
        RuntimeError,
        match="Gemini evaluation failed"
    ):
        asyncio.run(
            rag_evaluation_service.evaluate_rag(
                question="What is machine learning?",
                answer="Machine learning is AI.",
                contexts=["Machine learning context."]
            )
        )