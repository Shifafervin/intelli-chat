from app.database.connection import SessionLocal
from app.services.user_service import user_service

def test_authentication():

    db = SessionLocal()

    try:
        user = user_service.authenticate_user(
            db=db,
            email="diagnostic_839271@example.com",
            password="MySecurePassword123"
        )

        if user:
            print("CORRECT PASSWORD: Authentication successful")
        else:
            print("CORRECT PASSWORD: Authentication failed")

        user = user_service.authenticate_user(
            db=db,
            email="diagnostic_839271@example.com",
            password="WrongPassword123"
        )

        if user:
            print("WRONG PASSWORD: Authentication successful")
        else:
            print("WRONG PASSWORD: Authentication rejected")

        user = user_service.authenticate_user(
            db=db,
            email="notfound@example.com",
            password="SomePassword123"
        )

        if user:
            print("UNKNOWN EMAIL: Authentication successful")
        else:
            print("UNKNOWN EMAIL: Authentication rejected")

    finally:
        db.close()


if __name__ == "__main__":
    test_authentication()