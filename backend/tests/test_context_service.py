from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
import pytest
import uuid
from app.services.context_service import ContextService
from app.services import context_service as context_module
from app.services.context_service import context_service
from app.services.llm_service import llm_service


@pytest.fixture
def sample_messages():
    return [
        SimpleNamespace(role="user", content="Old message"),
        SimpleNamespace(role="assistant", content="Middle message"),
        SimpleNamespace(role="user", content="Latest message"),
    ]


@pytest.mark.anyio
async def test_context_within_token_budget(monkeypatch, sample_messages):

    monkeypatch.setattr(
        context_module.message_repository,
        "get_all_by_conversation",
        lambda **kwargs: sample_messages
    )

    monkeypatch.setattr(
        context_module.settings,
        "MAX_CONTEXT_TOKENS",
        100
    )

    mock_count = AsyncMock(return_value=50)

    monkeypatch.setattr(
        context_module.llm_service,
        "count_tokens",
        mock_count
    )

    service = ContextService()

    result = await service.get_conversation_context(
        db=None,
        conversation_id=None
    )

    assert len(result) == 3
    assert result[0]["content"] == "Old message"
    assert result[1]["content"] == "Middle message"
    assert result[2]["content"] == "Latest message"


@pytest.mark.anyio
async def test_old_messages_removed_when_budget_exceeded(
    monkeypatch,
    sample_messages
):

    monkeypatch.setattr(
        context_module.message_repository,
        "get_all_by_conversation",
        lambda **kwargs: sample_messages
    )

    monkeypatch.setattr(
        context_module.settings,
        "MAX_CONTEXT_TOKENS",
        10
    )

    mock_count = AsyncMock(
        side_effect=[4, 8, 12]
    )

    monkeypatch.setattr(
        context_module.llm_service,
        "count_tokens",
        mock_count
    )

    service = ContextService()

    result = await service.get_conversation_context(
        db=None,
        conversation_id=None
    )

    assert len(result) == 2
    assert result[0]["content"] == "Middle message"
    assert result[1]["content"] == "Latest message"


@pytest.mark.anyio
async def test_oversized_latest_message_rejected(
    monkeypatch,
    sample_messages
):

    monkeypatch.setattr(
        context_module.message_repository,
        "get_all_by_conversation",
        lambda **kwargs: sample_messages
    )

    monkeypatch.setattr(
        context_module.settings,
        "MAX_CONTEXT_TOKENS",
        10
    )

    mock_count = AsyncMock(return_value=15)

    monkeypatch.setattr(
        context_module.llm_service,
        "count_tokens",
        mock_count
    )

    service = ContextService()

    with pytest.raises(ValueError):
        await service.get_conversation_context(
            db=None,
            conversation_id=None
        )


@pytest.mark.anyio
async def test_additional_message_included_in_context(
    sample_messages,
    monkeypatch
):
    monkeypatch.setattr(
        "app.services.context_service.message_repository.get_all_by_conversation",
        lambda **kwargs: sample_messages
    )

    async def mock_count_tokens(messages, system_prompt=None):
        return 50

    monkeypatch.setattr(
        llm_service,
        "count_tokens",
        mock_count_tokens
    )

    new_message = {
        "role": "user",
        "content": "New message"
    }

    result = await context_service.get_conversation_context(
        db=None,
        conversation_id=uuid.uuid4(),
        additional_message=new_message
    )

    assert result[-1] == new_message
    assert len(result) == 4      

@pytest.mark.anyio
async def test_oversized_additional_message_rejected(monkeypatch):
    
    # Mock database query: return no existing messages
    monkeypatch.setattr(
        "app.services.context_service.message_repository.get_all_by_conversation",
        lambda **kwargs: []
    )

    # Simulate a message exceeding the token budget
    async def mock_count_tokens(messages, system_prompt=None):
        return 9000

    monkeypatch.setattr(
        llm_service,
        "count_tokens",
        mock_count_tokens
    )

    with pytest.raises(ValueError):
        await context_service.get_conversation_context(
            db=None,
            conversation_id=uuid.uuid4(),
            additional_message={
                "role": "user",
                "content": "Very large message"
            }
        )