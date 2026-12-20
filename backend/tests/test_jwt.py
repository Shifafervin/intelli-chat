from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from app.core.config import settings
from app.core.jwt import create_access_token, verify_access_token


def test_valid_token():
    user_id = str(uuid4())

    token = create_access_token(user_id)

    assert verify_access_token(token) == user_id


def test_expired_token():
    payload = {
        "sub": str(uuid4()),
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    assert verify_access_token(token) is None


def test_invalid_signature():
    user_id = str(uuid4())

    token = jwt.encode(
        {"sub": user_id},
        "incorrect-test-secret-key-with-more-than-32-bytes",
        algorithm=settings.ALGORITHM
    )

    assert verify_access_token(token) is None


def test_missing_subject():
    token = jwt.encode(
        {"exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    assert verify_access_token(token) is None


def test_invalid_uuid_subject():
    token = jwt.encode(
        {
            "sub": "not-a-valid-uuid",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5)
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    assert verify_access_token(token) is None