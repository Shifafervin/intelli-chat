import uuid

from fastapi.testclient import TestClient
from app.main import app
from app.core.jwt import create_access_token


def test_chat_rate_limit():

    client = TestClient(
        app,
        base_url="http://localhost",
        client=("198.51.100.77", 50000)
    )
    user_id = str(uuid.uuid4())

    token = create_access_token(user_id)

    headers = {
        "Authorization": f"Bearer {token}"
    }

    url = (
        "/conversations/"
        "00000000-0000-0000-0000-000000000001/chat/"
    )

    payload = {
        "content": "Hello, how are you?"
    }

    # First 10 requests should pass rate limiting.
    # They return 404 because the conversation doesn't exist.
    for _ in range(10):

        response = client.post(
            url,
            json=payload,
            headers=headers
        )

        assert response.status_code == 404

    # The 11th request should be rate-limited.
    response = client.post(
        url,
        json=payload,
        headers=headers
    )

    assert response.status_code == 429