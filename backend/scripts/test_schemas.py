from pydantic import ValidationError
from app.schemas.user import UserCreate


def test_valid_user():
    user = UserCreate(
        email="test@example.com",
        username="testuser",
        password="mypassword123"
    )

    print("VALID USER:", user.model_dump())


def test_invalid_email():
    try:
        UserCreate(
            email="invalid-email",
            username="testuser",
            password="mypassword123"
        )
    except ValidationError as error:
        print("INVALID EMAIL REJECTED")
        print(error)


def test_short_password():
    try:
        UserCreate(
            email="test@example.com",
            username="testuser",
            password="123"
        )
    except ValidationError as error:
        print("SHORT PASSWORD REJECTED")
        print(error)


if __name__ == "__main__":
    test_valid_user()
    test_invalid_email()
    test_short_password()

    