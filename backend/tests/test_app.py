from decimal import Decimal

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


def test_ai_chat_endpoint(client, db_session, monkeypatch):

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
        "app.api.chat.llm_service.generate_response",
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

    async def mock_stream_response(messages, on_usage=None):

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
        "app.api.chat.llm_service.stream_response",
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
    
       