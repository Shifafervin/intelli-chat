import asyncio
import json
import pytest

from app.services.rag_service import RAGService


@pytest.mark.parametrize(
    "answer, expected_chunk_ids",
    [
        # One valid citation
        (
            "IntelliChat uses all-MiniLM-L6-v2. [Source 1]",
            ["chunk-123"]
        ),

        # Multiple citations
        (
            "First fact [Source 1]. Second fact [Source 3].",
            ["chunk-123", "chunk-789"]
        ),
        ("First fact [Source 1, Source 3].", ["chunk-123", "chunk-789"]),
        # No citations
        (
            "The documents do not contain this information.",
            []
        ),

        # Invalid source number
        (
            "This information is supported by [Source 99].",
            []
        ),

        # Duplicate citations
        (
            "Fact one [Source 2]. Fact two [Source 2].",
            ["chunk-456"]
        )
    ]
)
def test_generate_rag_response_source_filtering(
    monkeypatch,
    answer,
    expected_chunk_ids
):

    service = RAGService()

    candidate_chunks = [
        {
            "document_id": "doc-123",
            "filename": "knowledge.txt",
            "chunk_id": "chunk-123",
            "content": "IntelliChat uses all-MiniLM-L6-v2.",
            "similarity": 0.85
        },
        {
            "document_id": "doc-456",
            "filename": "knowledge.txt",
            "chunk_id": "chunk-456",
            "content": "IntelliChat uses PostgreSQL.",
            "similarity": 0.75
        },
        {
            "document_id": "doc-789",
            "filename": "knowledge.txt",
            "chunk_id": "chunk-789",
            "content": "IntelliChat uses Gemini.",
            "similarity": 0.65
        }
    ]

    # Mock hybrid search
    def mock_hybrid_search(db, query_text, user_id, top_k):
        assert query_text == "Which embedding model does IntelliChat use?"
        assert top_k == 5
        return candidate_chunks

    monkeypatch.setattr(
        "app.services.rag_service.hybrid_search",
        mock_hybrid_search
    )

    # Mock token counting
    async def mock_count_tokens(messages, system_prompt=None):
        return 100

    monkeypatch.setattr(
        "app.services.rag_service.llm_service.count_tokens",
        mock_count_tokens
    )

    # Mock Gemini response
    async def mock_generate_response(messages, system_prompt=None):
        return {
            "response": json.dumps({
                "answer": answer,
                "topic": "Embedding Model"
            }),
            "model": "test-model",
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "total_tokens": 120
        }

    monkeypatch.setattr(
        "app.services.rag_service.llm_service.generate_response",
        mock_generate_response
    )

    result = asyncio.run(
        service.generate_rag_response(
            db=None,
            query="Which embedding model does IntelliChat use?",
            user_id="test-user",
            top_k=5
        )
    )

    assert result["answer"] == answer
    assert result["topic"] == "Embedding Model"

    actual_chunk_ids = [
        source["chunk_id"]
        for source in result["sources"]
    ]

    assert actual_chunk_ids == expected_chunk_ids

    assert result["model"] == "test-model"
    assert result["total_tokens"] == 120