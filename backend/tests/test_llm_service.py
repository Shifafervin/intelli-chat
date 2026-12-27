import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.llm_service import LLMService
from pydantic import ValidationError
from app.schemas.chat import StructuredAIResponse
from app.core.config import settings
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock
from app.services.llm_service import StructuredAIResponse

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

    # Verify sampling parameters passed to Gemini
    call_args = mock_generate.await_args.kwargs
    config = call_args["config"]

    assert config["temperature"] == settings.GEMINI_TEMPERATURE
    assert config["top_p"] == settings.GEMINI_TOP_P
    assert config["top_k"] == settings.GEMINI_TOP_K
    assert config["seed"] == settings.GEMINI_SEED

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

        # Verify streaming sampling parameters
    config = call_args["config"]

    assert config["temperature"] == settings.GEMINI_TEMPERATURE
    assert config["top_p"] == settings.GEMINI_TOP_P
    assert config["top_k"] == settings.GEMINI_TOP_K
    assert config["seed"] == settings.GEMINI_SEED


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


@pytest.mark.anyio
async def test_stream_response_closes_on_cancellation(monkeypatch):

    from app.services import llm_service

    chunk = MagicMock()
    chunk.text = "Hello "
    chunk.usage_metadata = None

    class MockStream:
        def __init__(self):
            self.closed = False
            self.sent = False

        def __aiter__(self):
            return self

        async def __anext__(self):
            if not self.sent:
                self.sent = True
                return chunk
            raise StopAsyncIteration

        async def aclose(self):
            self.closed = True

    mock_stream = MockStream()

    mock_generate_stream = AsyncMock(
        return_value=mock_stream
    )

    monkeypatch.setattr(
        llm_service.client.aio.models,
        "generate_content_stream",
        mock_generate_stream
    )

    service = LLMService()

    response_stream = service.stream_response(
        [{"role": "user", "content": "Hi"}]
    )

    # Receive only the first chunk
    first_chunk = await anext(response_stream)

    assert first_chunk == "Hello "

    # Simulate the consumer stopping early
    await response_stream.aclose()

    # Verify that the Gemini stream was closed
    assert mock_stream.closed is True


def test_build_langchain_messages():

    service = LLMService()

    messages = [
        {"role": "user", "content": "What is Python?"},
        {"role": "assistant", "content": "Python is a programming language."}
    ]

    result = service._build_langchain_messages(
        messages,
        "You are a helpful assistant."
    )

    assert len(result) == 3

    assert result[0].type == "system"
    assert "REAL-TIME DATE AND TIME" in result[0].content
    assert result[1].type == "human"
    assert result[1].content == "What is Python?"

    assert result[2].type == "ai"
    assert result[2].content == "Python is a programming language."

def test_generate_response_langchain(monkeypatch):

    service = LLMService()

    # Mock the validated structured response
    parsed_response = StructuredAIResponse(
        answer="Python is a programming language.",
        topic="Python"
    )

    # Mock token usage metadata
    raw_response = MagicMock()
    raw_response.usage_metadata = {
        "input_tokens": 100,
        "output_tokens": 50,
        "total_tokens": 150
    }

    # Mock LangChain's structured model
    mock_structured_model = MagicMock()
    mock_structured_model.ainvoke = AsyncMock(
        return_value={
            "parsed": parsed_response,
            "raw": raw_response
        }
    )

    mock_model = MagicMock()
    mock_model.with_structured_output.return_value = mock_structured_model

    monkeypatch.setattr(
        "app.services.llm_service.langchain_model",
        mock_model
    )

    messages = [
        {"role": "user", "content": "What is Python?"}
    ]

    result = asyncio.run(
        service.generate_response_langchain(messages)
    )

    response_data = json.loads(result["response"])

    assert response_data["answer"] == "Python is a programming language."
    assert response_data["topic"] == "Python"

    assert result["prompt_tokens"] == 100
    assert result["completion_tokens"] == 50
    assert result["total_tokens"] == 150

    mock_model.with_structured_output.assert_called_once()
    mock_structured_model.ainvoke.assert_awaited_once()


@pytest.mark.anyio
async def test_stream_response_langchain(monkeypatch):

    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from app.services import llm_service

    # Mock LangChain streaming chunks
    chunk1 = SimpleNamespace(
        content="Hello ",
        usage_metadata=None
    )

    chunk2 = SimpleNamespace(
        content="World!",
        usage_metadata={
            "input_tokens": 10,
            "output_tokens": 5,
            "total_tokens": 15
        }
    )

    async def mock_stream():
        yield chunk1
        yield chunk2

    mock_model = MagicMock()
    mock_model.astream.return_value = mock_stream()

    monkeypatch.setattr(
        llm_service,
        "langchain_model",
        mock_model
    )

    usage_data = {}

    def on_usage(data):
        usage_data.update(data)

    service = LLMService()

    messages = [
        {"role": "user", "content": "Hi"}
    ]

    result = []

    async for text in service.stream_response_langchain(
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

    mock_model.astream.assert_called_once()

@pytest.mark.anyio
async def test_stream_response_langchain_without_usage(monkeypatch):

    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from app.services import llm_service

    chunk = SimpleNamespace(
        content="Hello!",
        usage_metadata=None
    )

    async def mock_stream():
        yield chunk

    mock_model = MagicMock()
    mock_model.astream.return_value = mock_stream()

    monkeypatch.setattr(
        llm_service,
        "langchain_model",
        mock_model
    )

    usage_data = {}

    def on_usage(data):
        usage_data.update(data)

    service = LLMService()

    result = []

    async for text in service.stream_response_langchain(
        [{"role": "user", "content": "Hi"}],
        on_usage=on_usage
    ):
        result.append(text)

    assert result == ["Hello!"]
    assert usage_data == {}

@pytest.mark.anyio
async def test_stream_response_langchain_content_blocks(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from app.services import llm_service

    chunk = SimpleNamespace(
        content=[
            {"type": "text", "text": "Hello "},
            {"type": "text", "text": "World!"},
        ],
        usage_metadata=None
    )

    async def mock_stream():
        yield chunk

    mock_model = MagicMock()
    mock_model.astream.return_value = mock_stream()

    monkeypatch.setattr(
        llm_service,
        "langchain_model",
        mock_model
    )

    service = LLMService()
    result = []

    async for text in service.stream_response_langchain(
        [{"role": "user", "content": "Hi"}]
    ):
        result.append(text)

    assert result == ["Hello ", "World!"]


@pytest.mark.anyio
async def test_stream_response_langchain_closes_on_cancellation(monkeypatch):
    from types import SimpleNamespace
    from app.services import llm_service

    class MockStream:
        def __init__(self):
            self.closed = False
            self.sent = False

        def __aiter__(self):
            return self

        async def __anext__(self):
            if not self.sent:
                self.sent = True
                return SimpleNamespace(
                    content="Hello",
                    usage_metadata=None
                )
            await asyncio.sleep(10)

        async def aclose(self):
            self.closed = True

    mock_stream = MockStream()

    class MockModel:
        def astream(self, messages):
            return mock_stream

    monkeypatch.setattr(
        llm_service,
        "langchain_model",
        MockModel()
    )

    service = LLMService()

    response_stream = service.stream_response_langchain(
        [{"role": "user", "content": "Hi"}]
    )

    first_chunk = await response_stream.__anext__()

    assert first_chunk == "Hello"

    await response_stream.aclose()

    assert mock_stream.closed is True
