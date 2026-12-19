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


@pytest.mark.anyio
async def test_count_tokens(monkeypatch):

    from app.services import llm_service

    # Mock Gemini token-counting responses
    mock_message_result = MagicMock()
    mock_message_result.total_tokens = 15

    mock_system_result = MagicMock()
    mock_system_result.total_tokens = 5

    mock_count = AsyncMock(
        side_effect=[
            mock_message_result,
            mock_system_result
        ]
    )

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "count_tokens",
        mock_count
    )

    service = LLMService()

    result = await service.count_tokens(
        messages=[
            {"role": "user", "content": "What is Python?"},
            {"role": "assistant", "content": "Python is a programming language."}
        ],
        system_prompt="You are a helpful assistant."
    )

    # Verify total token count
    assert result == 20

    # Verify Gemini was called twice
    assert mock_count.await_count == 2

    # Verify assistant role was converted to model
    first_call = mock_count.await_args_list[0]
    contents = first_call.kwargs["contents"]

    assert contents[0]["role"] == "user"
    assert contents[1]["role"] == "model"   

@pytest.mark.anyio
async def test_generate_title(monkeypatch):

    from app.services import llm_service

    mock_response = MagicMock()
    mock_response.text = '"Python Programming Basics"'

    mock_generate = AsyncMock(return_value=mock_response)

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content",
        mock_generate
    )

    service = LLMService()

    result = await service.generate_title(
        "Explain Python programming basics"
    )

    assert result == "Python Programming Basics"

    mock_generate.assert_awaited_once()        


@pytest.mark.anyio
async def test_stream_response(monkeypatch):

    from app.services import llm_service

    # Mock streaming chunks
    chunk1 = MagicMock()
    chunk1.text = "Hello "
    chunk1.usage_metadata = None

    chunk2 = MagicMock()
    chunk2.text = "World!"
    chunk2.usage_metadata.prompt_token_count = 10
    chunk2.usage_metadata.candidates_token_count = 5
    chunk2.usage_metadata.total_token_count = 15

    async def mock_stream():
        yield chunk1
        yield chunk2

    mock_generate_stream = AsyncMock(return_value=mock_stream())

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content_stream",
        mock_generate_stream
    )

    usage_data = {}

    def on_usage(data):
        usage_data.update(data)

    service = LLMService()

    messages = [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"}
    ]

    result = []

    async for text in service.stream_response(
        messages,
        on_usage=on_usage
    ):
        result.append(text)

    assert result == ["Hello ", "World!"]

    assert usage_data == {
        "prompt_tokens": 10,
        "completion_tokens": 5,
        "total_tokens": 15
    }

    mock_generate_stream.assert_awaited_once()

    call_args = mock_generate_stream.await_args.kwargs

    assert call_args["contents"][0]["role"] == "user"
    assert call_args["contents"][1]["role"] == "model"    

@pytest.mark.anyio
async def test_stream_response_without_usage_metadata(monkeypatch):

    from app.services import llm_service

    chunk = MagicMock()
    chunk.text = "Hello!"
    chunk.usage_metadata = None

    async def mock_stream():
        yield chunk

    mock_generate_stream = AsyncMock(return_value=mock_stream())

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content_stream",
        mock_generate_stream
    )

    usage_data = {}

    def on_usage(data):
        usage_data.update(data)

    service = LLMService()

    result = []

    async for text in service.stream_response(
        [{"role": "user", "content": "Hi"}],
        on_usage=on_usage
    ):
        result.append(text)

    assert result == ["Hello!"]

    # No usage metadata means callback should not be called.
    assert usage_data == {}    


@pytest.mark.anyio
async def test_generate_response_without_usage_metadata(monkeypatch):

    from app.services import llm_service

    mock_response = MagicMock()
    mock_response.text = json.dumps({
        "answer": "Python is a programming language.",
        "topic": "Programming"
    })
    mock_response.usage_metadata = None

    mock_generate = AsyncMock(return_value=mock_response)

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content",
        mock_generate
    )

    service = LLMService()

    result = await service.generate_response([
        {"role": "user", "content": "What is Python?"}
    ])

    assert result["prompt_tokens"] == 0
    assert result["completion_tokens"] == 0
    assert result["total_tokens"] == 0

    structured_data = json.loads(result["response"])
    assert structured_data["answer"] == "Python is a programming language."