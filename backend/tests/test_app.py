from decimal import Decimal
from unittest.mock import patch
import uuid

def test_application_starts(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200

def test_conversations_require_authentication(client):
    response = client.get("/conversations/")

    assert response.status_code == 401

def test_user_registration(client):
    response = client.post(
        "/users/register",
        json={
            "email": "pytest@example.com",
            "username": "pytest_user",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "pytest@example.com"
    assert data["username"] == "pytest_user"
    assert "hashed_password" not in data
    assert "password" not in data


def test_user_login(client):
    # First register a user
    client.post(
        "/users/register",
        json={
            "email": "login@example.com",
            "username": "login_user",
            "password": "TestPassword123"
        }
    )

    # Then log in
    response = client.post(
        "/users/login",
        json={
            "email": "login@example.com",
            "password": "TestPassword123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_get_current_user(client):
    # Register user
    client.post(
        "/users/register",
        json={
            "email": "profile@example.com",
            "username": "profile_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login_response = client.post(
        "/users/login",
        json={
            "email": "profile@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Access protected profile endpoint
    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"


def test_create_conversation(client):
    # Register user
    client.post(
        "/users/register",
        json={
            "email": "chat@example.com",
            "username": "chat_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login_response = client.post(
        "/users/login",
        json={
            "email": "chat@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    # Create conversation
    response = client.post(
        "/conversations/",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "title": "My First AI Chat"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "My First AI Chat"
    assert data["user_id"] is not None
    assert data["id"] is not None


def test_get_user_conversations(client):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "list@example.com",
            "username": "list_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "list@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create two conversations
    client.post(
        "/conversations/",
        headers=headers,
        json={"title": "First Conversation"}
    )

    client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Second Conversation"}
    )

    # Retrieve user's conversations
    response = client.get(
        "/conversations/",
        headers=headers
    )

    assert response.status_code == 200

    conversations = response.json()

    assert len(conversations) == 2

    titles = [conversation["title"] for conversation in conversations]

    assert "First Conversation" in titles
    assert "Second Conversation" in titles


def test_get_single_conversation(client):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "single@example.com",
            "username": "single_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "single@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    create_response = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "My Important Conversation"}
    )

    conversation_id = create_response.json()["id"]

    # Retrieve that conversation
    response = client.get(
        f"/conversations/{conversation_id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == conversation_id
    assert data["title"] == "My Important Conversation"

def test_update_conversation_title(client):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "update@example.com",
            "username": "update_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "update@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    create_response = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Old Conversation Title"}
    )

    conversation_id = create_response.json()["id"]

    # Update conversation title
    response = client.patch(
        f"/conversations/{conversation_id}",
        headers=headers,
        json={"title": "Updated Conversation Title"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Conversation Title"

    # Verify update persisted in database
    get_response = client.get(
        f"/conversations/{conversation_id}",
        headers=headers
    )

    assert get_response.status_code == 200
    assert get_response.json()["title"] == "Updated Conversation Title"

def test_delete_conversation(client):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "delete@example.com",
            "username": "delete_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "delete@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    create_response = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Conversation To Delete"}
    )

    conversation_id = create_response.json()["id"]

    # Delete conversation
    response = client.delete(
        f"/conversations/{conversation_id}",
        headers=headers
    )

    assert response.status_code == 204
    assert response.content == b""

    # Verify conversation no longer exists
    get_response = client.get(
        f"/conversations/{conversation_id}",
        headers=headers
    )

    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Conversation not found"

def test_user_cannot_delete_another_users_conversation(client):

    # Register User A
    client.post(
        "/users/register",
        json={
            "email": "owner@example.com",
            "username": "owner_user",
            "password": "TestPassword123"
        }
    )

    # Login User A
    login_a = client.post(
        "/users/login",
        json={
            "email": "owner@example.com",
            "password": "TestPassword123"
        }
    )

    token_a = login_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # User A creates a conversation
    conversation = client.post(
        "/conversations/",
        headers=headers_a,
        json={"title": "Private Conversation"}
    )

    conversation_id = conversation.json()["id"]

    # Register User B
    client.post(
        "/users/register",
        json={
            "email": "attacker@example.com",
            "username": "attacker_user",
            "password": "TestPassword123"
        }
    )

    # Login User B
    login_b = client.post(
        "/users/login",
        json={
            "email": "attacker@example.com",
            "password": "TestPassword123"
        }
    )

    token_b = login_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User B attempts to delete User A's conversation
    response = client.delete(
        f"/conversations/{conversation_id}",
        headers=headers_b
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"

    # Verify User A's conversation still exists
    owner_response = client.get(
        f"/conversations/{conversation_id}",
        headers=headers_a
    )

    assert owner_response.status_code == 200
    assert owner_response.json()["title"] == "Private Conversation"

def test_create_message(client):
    # Register user
    client.post(
        "/users/register",
        json={
            "email": "message@example.com",
            "username": "message_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login_response = client.post(
        "/users/login",
        json={
            "email": "message@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Create conversation
    conversation_response = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Message Test"}
    )

    conversation_id = conversation_response.json()["id"]

    # Create message
    response = client.post(
        f"/conversations/{conversation_id}/messages/",
        headers=headers,
        json={"content": "Hello IntelliChat!"}
    )

    assert response.status_code == 201

    data = response.json()

    assert data["content"] == "Hello IntelliChat!"
    assert data["role"] == "user"
    assert data["conversation_id"] == conversation_id


def test_user_cannot_access_another_users_conversation(client):

    # Register User A
    client.post(
        "/users/register",
        json={
            "email": "usera@example.com",
            "username": "user_a",
            "password": "TestPassword123"
        }
    )

    # Login User A
    login_a = client.post(
        "/users/login",
        json={
            "email": "usera@example.com",
            "password": "TestPassword123"
        }
    )

    token_a = login_a.json()["access_token"]

    # User A creates a conversation
    conversation = client.post(
        "/conversations/",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "Private Conversation"}
    )

    conversation_id = conversation.json()["id"]

    # Register User B
    client.post(
        "/users/register",
        json={
            "email": "userb@example.com",
            "username": "user_b",
            "password": "TestPassword123"
        }
    )

    # Login User B
    login_b = client.post(
        "/users/login",
        json={
            "email": "userb@example.com",
            "password": "TestPassword123"
        }
    )

    token_b = login_b.json()["access_token"]

    # User B attempts to access User A's conversation
    response = client.get(
        f"/conversations/{conversation_id}",
        headers={"Authorization": f"Bearer {token_b}"}
    )

    assert response.status_code == 404


from app.models.token_usage import TokenUsage
from app.models.search_usage import SearchUsage


def test_ai_chat_endpoint(client, db_session, monkeypatch):
    # Mock Gemini token counting
    async def mock_count_tokens(messages, system_prompt=None):
        return 20

    monkeypatch.setattr(
        "app.api.chat.llm_service.count_tokens",
        mock_count_tokens
    )

    # Mock Gemini response
    async def mock_generate_response(messages):
        return {
            "response": "Hello! I am IntelliChat.",
            "model": "gemini-3.5-flash-lite",
            "prompt_tokens": 20,
            "completion_tokens": 10,
            "total_tokens": 30
        }

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_response_langchain",
        mock_generate_response
    )

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "ai_test@example.com",
            "username": "ai_test_user",
            "password": "TestPassword123"
        }
    )

    # Login user
    login_response = client.post(
        "/users/login",
        json={
            "email": "ai_test@example.com",
            "password": "TestPassword123"
        }
    )

    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation_response = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "AI Test Conversation"}
    )

    conversation_id = conversation_response.json()["id"]

    # Send message to AI
    response = client.post(
        f"/conversations/{conversation_id}/chat/",
        headers=headers,
        json={"content": "Hello IntelliChat!"}
    )

    # Check API response
    assert response.status_code == 200

    data = response.json()

    assert data["user_message"]["content"] == "Hello IntelliChat!"
    assert data["assistant_message"]["content"] == "Hello! I am IntelliChat."
    assert data["user_message"]["role"] == "user"
    assert data["assistant_message"]["role"] == "assistant"

    # Check token usage
    assert data["prompt_tokens"] == 20
    assert data["completion_tokens"] == 10
    assert data["total_tokens"] == 30

    # Verify messages were saved in the database
    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200

    messages = messages_response.json()

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"

    # Verify token usage was saved
    usage = db_session.query(TokenUsage).filter(
        TokenUsage.conversation_id == conversation_id
    ).first()

    assert usage is not None
    assert usage.prompt_tokens == 20
    assert usage.completion_tokens == 10
    assert usage.total_tokens == 30

def test_streaming_chat_endpoint(client, db_session, monkeypatch):
    # Mock Gemini token counting
    async def mock_count_tokens(messages, system_prompt=None):
        return 20

    monkeypatch.setattr(
        "app.api.chat.llm_service.count_tokens",
        mock_count_tokens
    )

    # Mock conversation title generation
    async def mock_generate_title(user_message):
        return "Streaming Test"

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_title",
        mock_generate_title
    )

    async def mock_stream_response(
        messages,
        system_prompt=None,
        on_usage=None
    ):

        yield "Hello "
        yield "from "
        yield "IntelliChat!"

        if on_usage:
            on_usage({
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25
            })

    monkeypatch.setattr(
        "app.api.chat.llm_service.stream_response_langchain",
        mock_stream_response
    )

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "stream@example.com",
            "username": "stream_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "stream@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Streaming Test"}
    )

    conversation_id = conversation.json()["id"]

    # Test streaming
    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Hello AI"}
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    assert '"chunk": "Hello "' in response.text
    assert '"chunk": "from "' in response.text
    assert '"chunk": "IntelliChat!"' in response.text
    assert '"done": true' in response.text

        # Verify streaming token usage was saved
    usage = db_session.query(TokenUsage).filter(
        TokenUsage.conversation_id == conversation_id
    ).first()

    assert usage is not None
    assert usage.prompt_tokens == 10
    assert usage.completion_tokens == 15
    assert usage.total_tokens == 25

    assert usage.estimated_cost == Decimal("0")
    assert usage.metadata_json["cost_status"] == "free_tier_no_charge"

def test_chat_blocks_user_over_monthly_limit(client, monkeypatch):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "spend_limit@example.com",
            "username": "spend_limit_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "spend_limit@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Spending Limit Test"}
    )

    conversation_id = conversation.json()["id"]

    # Simulate exceeded spending limit
    monkeypatch.setattr(
        "app.api.chat.cost_service.is_monthly_limit_exceeded",
        lambda db, user_id: True
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat/",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 429
    assert response.json()["detail"] == "Monthly API spending limit reached."

    # Verify rejected message was not saved
    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert messages_response.json() == []


def test_streaming_chat_blocks_user_over_monthly_limit(
    client,
    monkeypatch
):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "stream_spend@example.com",
            "username": "stream_spend_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "stream_spend@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Streaming Spending Test"}
    )

    conversation_id = conversation.json()["id"]

    # Simulate exceeded spending limit
    monkeypatch.setattr(
        "app.api.chat.cost_service.is_monthly_limit_exceeded",
        lambda db, user_id: True
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 429
    assert response.json()["detail"] == "Monthly API spending limit reached."
    # Verify rejected message was not saved
    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert messages_response.json() == []

import uuid

def test_update_nonexistent_conversation(client):

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "missing@example.com",
            "username": "missing_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "missing@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Generate a conversation ID that does not exist
    conversation_id = str(uuid.uuid4())

    # Attempt to update it
    response = client.patch(
        f"/conversations/{conversation_id}",
        headers=headers,
        json={"title": "Updated Title"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"

def test_chat_rejects_message_exceeding_context_limit(
    client,
    monkeypatch
):
    # Register user
    client.post(
        "/users/register",
        json={
            "email": "context_limit@example.com",
            "username": "context_limit_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "context_limit@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Context Limit Test"}
    )

    conversation_id = conversation.json()["id"]

    # Simulate context exceeding the token budget
    async def mock_get_context(
        db,
        conversation_id,
        additional_message=None
    ):
        raise ValueError(
            "The new message exceeds the available context token budget."
        )

    monkeypatch.setattr(
        "app.api.chat.context_service.get_conversation_context",
        mock_get_context
    )

    # Send oversized message
    response = client.post(
        f"/conversations/{conversation_id}/chat/",
        headers=headers,
        json={"content": "Test message"}
    )

    assert response.status_code == 413

    assert response.json()["detail"] == (
        "The new message exceeds the available context token budget."
    )

    # Verify rejected message was not saved
    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert messages_response.json() == []

def test_streaming_chat_rejects_message_exceeding_context_limit(
    client,
    monkeypatch
):
    client.post("/users/register", json={
        "email": "stream_limit@example.com",
        "username": "stream_limit_user",
        "password": "TestPassword123"
    })

    login = client.post("/users/login", json={
        "email": "stream_limit@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Streaming Context Limit Test"}
    )

    conversation_id = conversation.json()["id"]

    async def mock_get_context(
        db,
        conversation_id,
        additional_message=None
    ):
        raise ValueError(
            "The new message exceeds the available context token budget."
        )

    monkeypatch.setattr(
        "app.api.chat.context_service.get_conversation_context",
        mock_get_context
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Test message"}
    )

    assert response.status_code == 413
    assert response.json()["detail"] == (
        "The new message exceeds the available context token budget."
    )

    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert messages_response.json() == []

def test_chat_handles_gemini_api_failure(client, monkeypatch):
    client.post("/users/register", json={
        "email": "gemini_error@example.com",
        "username": "gemini_error_user",
        "password": "TestPassword123"
    })

    login = client.post("/users/login", json={
        "email": "gemini_error@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Gemini Error Test"}
    )

    conversation_id = conversation.json()["id"]

    async def mock_generate_response(messages):
        raise RuntimeError("Gemini API unavailable")

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_response_langchain",
        mock_generate_response
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat/",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AI service is temporarily unavailable"
    )

    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert len(messages_response.json()) == 1
    assert messages_response.json()[0]["content"] == "Hello"

def test_streaming_chat_conversation_not_found(client):
    client.post("/users/register", json={
        "email": "missing_chat@example.com",
        "username": "missing_chat_user",
        "password": "TestPassword123"
    })

    login = client.post("/users/login", json={
        "email": "missing_chat@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    missing_conversation_id = uuid.uuid4()

    response = client.post(
        f"/conversations/{missing_conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"

def test_streaming_chat_handles_gemini_failure(client, monkeypatch):
    client.post("/users/register", json={
        "email": "stream_error@example.com",
        "username": "stream_error_user",
        "password": "TestPassword123"
    })

    login = client.post("/users/login", json={
        "email": "stream_error@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Streaming Error Test"}
    )

    conversation_id = conversation.json()["id"]

    async def mock_stream_response(
        messages,
        system_prompt=None,
        on_usage=None
    ):
        raise RuntimeError("Gemini API unavailable")
        yield  # Makes this an async generator.

    monkeypatch.setattr(
        "app.api.chat.llm_service.stream_response_langchain",
        mock_stream_response
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 200
    assert '"error": "AI service is temporarily unavailable"' in response.text
    assert "AI service is temporarily unavailable" in response.text

    messages_response = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages_response.status_code == 200
    assert len(messages_response.json()) == 1
    assert messages_response.json()[0]["content"] == "Hello"

    async def mock_retrieve_document_context(
        db,
        query,
        user_id,
        conversation_id=None,
        top_k=5
    ):
        return {
            "context": "",
            "sources": []
        }


    monkeypatch.setattr(
        "app.api.chat.rag_service.retrieve_document_context",
        mock_retrieve_document_context
    )
    
def test_streaming_chat_without_usage_metadata(
    client,
    db_session,
    monkeypatch
):
    async def mock_count_tokens(messages, system_prompt=None):
        return 20

    monkeypatch.setattr(
        "app.api.chat.llm_service.count_tokens",
        mock_count_tokens
    )

    async def mock_generate_title(user_message):
        return "No Usage Metadata Test"

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_title",
        mock_generate_title
    )

    # Stream chunks without calling on_usage.
    async def mock_stream_response(
        messages,
        system_prompt=None,
        on_usage=None
    ):
        yield "Hello "
        yield "IntelliChat!"

    monkeypatch.setattr(
       "app.api.chat.llm_service.stream_response_langchain",
        mock_stream_response
    )

    # Register user
    client.post("/users/register", json={
        "email": "no_usage@example.com",
        "username": "no_usage_user",
        "password": "TestPassword123"
    })

    # Login
    login = client.post("/users/login", json={
        "email": "no_usage@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "No Usage Metadata Test"}
    )

    conversation_id = conversation.json()["id"]

    # Send streaming request
    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "Hello"}
    )

    assert response.status_code == 200
    assert '"chunk": "Hello "' in response.text
    assert '"chunk": "IntelliChat!"' in response.text
    assert '"done": true' in response.text

    # Verify assistant response was saved
    messages = client.get(
        f"/conversations/{conversation_id}/messages/",
        headers=headers
    )

    assert messages.status_code == 200
    assert len(messages.json()) == 2
    assert messages.json()[1]["content"] == "Hello IntelliChat!"

    # Verify token usage was not saved
    usage = db_session.query(TokenUsage).filter(
        TokenUsage.conversation_id == conversation_id
    ).first()

    assert usage is None

def test_streaming_chat_with_tavily_search(
    client,
    db_session,
    monkeypatch
):
    # Mock token counting
    async def mock_count_tokens(messages, system_prompt=None):
        return 20

    monkeypatch.setattr(
        "app.api.chat.llm_service.count_tokens",
        mock_count_tokens
    )

    # Mock title generation
    async def mock_generate_title(user_message):
        return "Tavily Integration Test"

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_title",
        mock_generate_title
    )

    # Force web search for this test
    monkeypatch.setattr(
        "app.api.chat.search_service.should_search",
        lambda query: True
    )

    # Allow monthly search credits
    monkeypatch.setattr(
        "app.api.chat.search_usage_service.is_monthly_limit_exceeded",
        lambda db: False
    )

    # Mock Tavily response
    async def mock_search_web(query):
        return {
            "query": query,
            "results": [
                {
                    "title": "Python Official Downloads",
                    "url": "https://www.python.org/downloads/",
                    "content": "Python is a programming language.",
                    "published_date": "2026-12-01"
                }
            ],
            "usage": {"credits": 1},
            "request_id": "test-tavily-request",
            "response_time": 0.01
        }

    monkeypatch.setattr(
        "app.api.chat.search_service.search_web",
        mock_search_web
    )

    # Mock Gemini streaming response
    async def mock_stream_response(
        messages,
        system_prompt=None,
        on_usage=None
    ):
        yield "Python is a programming language."

        if on_usage:
            on_usage({
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25
            })

    monkeypatch.setattr(
        "app.api.chat.llm_service.stream_response_langchain",
        mock_stream_response
    )

    # Register user
    client.post("/users/register", json={
        "email": "tavily@example.com",
        "username": "tavily_user",
        "password": "TestPassword123"
    })

    # Login
    login = client.post("/users/login", json={
        "email": "tavily@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Tavily Test"}
    )

    conversation_id = conversation.json()["id"]

    # Send streaming chat request
    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "What is the latest Python release?"}
    )

    # Verify response
    assert response.status_code == 200
    assert '"sources"' in response.text
    assert "Python Official Downloads" in response.text
    assert "Python is a programming language." in response.text
    assert '"done": true' in response.text

    # Verify Tavily usage was saved
    usage = db_session.query(SearchUsage).filter(
        SearchUsage.request_id == "test-tavily-request"
    ).first()

    assert usage is not None
    assert usage.credits_used == 1
    assert usage.provider == "tavily"


def test_streaming_chat_when_tavily_limit_reached(
    client,
    db_session,
    monkeypatch
):
    # Mock token counting
    async def mock_count_tokens(messages, system_prompt=None):
        return 20

    monkeypatch.setattr(
        "app.api.chat.llm_service.count_tokens",
        mock_count_tokens
    )

    # Mock title generation
    async def mock_generate_title(user_message):
        return "Search Limit Test"

    monkeypatch.setattr(
        "app.api.chat.llm_service.generate_title",
        mock_generate_title
    )

    # Force web search
    monkeypatch.setattr(
        "app.api.chat.search_service.should_search",
        lambda query: True
    )

    # Simulate monthly credit limit reached
    monkeypatch.setattr(
        "app.api.chat.search_usage_service.is_monthly_limit_exceeded",
        lambda db: True
    )

    # Track whether Tavily is called
    search_called = False

    async def mock_search_web(query):
        nonlocal search_called
        search_called = True
        return {"results": [], "usage": {"credits": 1}}

    monkeypatch.setattr(
        "app.api.chat.search_service.search_web",
        mock_search_web
    )

    # Capture system prompt passed to Gemini
    captured_prompt = None

    async def mock_stream_response(
        messages,
        system_prompt=None,
        on_usage=None
    ):
        nonlocal captured_prompt
        captured_prompt = system_prompt

        yield "I can still answer using my existing knowledge."

    monkeypatch.setattr(
        "app.api.chat.llm_service.stream_response_langchain",
        mock_stream_response
    )
        # Mock RAG document retrieval
    async def mock_retrieve_document_context(
        db,
        query,
        user_id,
        conversation_id=None,
        top_k=5
    ):
        return {
            "context": "",
            "sources": []
        }

    monkeypatch.setattr(
        "app.api.chat.rag_service.retrieve_document_context",
        mock_retrieve_document_context
    )

    # Register user
    client.post("/users/register", json={
        "email": "searchlimit@example.com",
        "username": "searchlimit_user",
        "password": "TestPassword123"
    })

    # Login
    login = client.post("/users/login", json={
        "email": "searchlimit@example.com",
        "password": "TestPassword123"
    })

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create conversation
    conversation = client.post(
        "/conversations/",
        headers=headers,
        json={"title": "Search Limit Test"}
    )

    conversation_id = conversation.json()["id"]

    # Send streaming request
    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        headers=headers,
        json={"content": "What is the latest Python release?"}
    )

    # Verify normal AI response still works
    assert response.status_code == 200
    assert "I can still answer using my existing knowledge." in response.text
    assert '"done": true' in response.text

    # Tavily must not be called
    assert search_called is False

    # Gemini should receive the fallback instruction
    assert captured_prompt is not None
    assert "LIVE WEB SEARCH UNAVAILABLE" in captured_prompt

    # No Tavily usage should be recorded
    usage = db_session.query(SearchUsage).all()
    assert len(usage) == 0
def test_security_headers(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert (
        response.headers["Referrer-Policy"]
        == "strict-origin-when-cross-origin"
    )
    assert (
        response.headers["Permissions-Policy"]
        == "camera=(), microphone=(), geolocation=()"
    )

from fastapi.testclient import TestClient
from app.main import app

def test_untrusted_host_is_rejected():
    test_client = TestClient(
        app,
        base_url="http://malicious.example"
    )

    try:
        response = test_client.get("/")
        assert response.status_code == 400
    finally:
        test_client.close()
