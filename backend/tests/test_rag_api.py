def test_rag_ask_success(client, monkeypatch):

    # Mock RAG service to avoid real Gemini and reranking calls
    async def mock_generate_rag_response(
        db,
        query,
        user_id,
        top_k=5,
        conversation_id=None
    ):
        return {
            "answer": "IntelliChat uses all-MiniLM-L6-v2. [Source 1]",
            "topic": "Embedding Model",
            "sources": [
                {
                    "document_id": "11111111-1111-1111-1111-111111111111",
                    "filename": "knowledge.txt",
                    "chunk_id": "22222222-2222-2222-2222-222222222222"
                }
            ],
            "model": "test-model",
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "total_tokens": 120
        }

    monkeypatch.setattr(
        "app.api.rag.rag_service.generate_rag_response",
        mock_generate_rag_response
    )

    # Register user
    client.post(
        "/users/register",
        json={
            "email": "rag_test@example.com",
            "username": "rag_test_user",
            "password": "TestPassword123"
        }
    )

    # Login
    login = client.post(
        "/users/login",
        json={
            "email": "rag_test@example.com",
            "password": "TestPassword123"
        }
    )

    token = login.json()["access_token"]

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Ask a question
    response = client.post(
        "/rag/ask",
        headers=headers,
        json={
            "query": "Which embedding model does IntelliChat use?",
            "top_k": 5
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "IntelliChat uses all-MiniLM-L6-v2. [Source 1]"
    )
    assert data["topic"] == "Embedding Model"
    assert len(data["sources"]) == 1
    assert data["sources"][0]["filename"] == "knowledge.txt"
    assert data["model"] == "test-model"
    assert data["total_tokens"] == 120

def test_rag_requires_authentication(client):

    response = client.post(
        "/rag/ask",
        json={
            "query": "Which embedding model does IntelliChat use?",
            "top_k": 5
        }
    )

    assert response.status_code == 401

def test_user_cannot_use_another_users_conversation(client):

    # Register User A
    client.post("/users/register", json={
        "email": "rag_owner@example.com",
        "username": "rag_owner",
        "password": "TestPassword123"
    })

    # Login User A
    login_a = client.post("/users/login", json={
        "email": "rag_owner@example.com",
        "password": "TestPassword123"
    })

    token_a = login_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # User A creates a conversation
    conversation = client.post(
        "/conversations/",
        headers=headers_a,
        json={"title": "Private RAG Conversation"}
    )

    conversation_id = conversation.json()["id"]

    # Register User B
    client.post("/users/register", json={
        "email": "rag_other@example.com",
        "username": "rag_other",
        "password": "TestPassword123"
    })

    # Login User B
    login_b = client.post("/users/login", json={
        "email": "rag_other@example.com",
        "password": "TestPassword123"
    })

    token_b = login_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User B attempts to use User A's conversation
    response = client.post(
        "/rag/ask",
        headers=headers_b,
        json={
            "query": "What does this document say?",
            "top_k": 5,
            "conversation_id": conversation_id
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found."
