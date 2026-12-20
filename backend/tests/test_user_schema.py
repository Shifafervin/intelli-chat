import pytest
from pydantic import ValidationError
from app.schemas.user import UserCreate


def test_valid_password():
    user = UserCreate(
        email="test@example.com",
        username="test_user",
        password="LongPassphrase123"
    )

    assert user.password == "LongPassphrase123"


def test_password_too_short():
    with pytest.raises(ValidationError):
        UserCreate(
            email="test@example.com",
            username="test_user",
            password="Short123"
        )


def test_password_only_whitespace():
    with pytest.raises(ValidationError):
        UserCreate(
            email="test@example.com",
            username="test_user",
            password="            "
        )


def test_password_exceeds_maximum_length():
    with pytest.raises(ValidationError):
        UserCreate(
            email="test@example.com",
            username="test_user",
            password="A" * 129
        )


