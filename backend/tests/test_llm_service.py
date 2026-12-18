import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.llm_service import LLMService
from pydantic import ValidationError
from app.schemas.chat import StructuredAIResponse

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.mark.anyio
async def test_generate_structured_response(monkeypatch):

    # Mock Gemini response
    mock_response = MagicMock()

    mock_response.text = json.dumps({
        "answer": "Python is a programming language.",
        "topic": "Programming"
    })

    mock_response.usage_metadata.prompt_token_count = 10
    mock_response.usage_metadata.candidates_token_count = 15
    mock_response.usage_metadata.total_token_count = 25

    # Mock Gemini API call
    mock_generate = AsyncMock(return_value=mock_response)

    from app.services import llm_service

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content",
        mock_generate
    )

    service = LLMService()

    result = await service.generate_response([
        {"role": "user", "content": "What is Python?"}
    ])

    # Validate returned JSON
    structured_data = json.loads(result["response"])

    assert structured_data["answer"] == "Python is a programming language."
    assert structured_data["topic"] == "Programming"

    assert result["prompt_tokens"] == 10
    assert result["completion_tokens"] == 15
    assert result["total_tokens"] == 25

def test_invalid_structured_response():

    invalid_data = {
        "answer": "Python is a programming language."
        # topic is missing
    }

    with pytest.raises(ValidationError):
        StructuredAIResponse.model_validate(invalid_data)    