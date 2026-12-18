import uuid
from app.database.connection import SessionLocal
from app.services.user_service import user_service
from app.repositories.user_repository import user_repository


def test_user_service():

    db = SessionLocal()

    unique_id = uuid.uuid4().hex[:8]

    email = f"service_{unique_id}@example.com"
    username = f"service_{unique_id}"

    new_user = None

    try:
        # 1. REGISTER USER
        new_user = user_service.register_user(
            db=db,
            email=email,
            username=username,
            hashed_password="demo_hash_not_for_authentication"
        )

        print("REGISTER:", new_user.email)

        # 2. GET USER
        retrieved_user = user_service.get_user(
            db,
            new_user.id
        )

        print("GET USER:", retrieved_user.username)

        # 3. TEST DUPLICATE EMAIL
        try:
            user_service.register_user(
                db=db,
                email=email,
                username=f"another_{unique_id}",
                hashed_password="demo_hash"
            )

        except ValueError as error:
            print("DUPLICATE EMAIL:", error)

        # 4. TEST DATABASE CONSTRAINT
        try:
            user_service.register_user(
                db=db,
                email=f"another_{unique_id}@example.com",
                username=username,
                hashed_password="demo_hash"
            )

        except ValueError as error:
            print("DUPLICATE USERNAME:", error)

        print("SERVICE TEST COMPLETED")

    except Exception as error:
        db.rollback()
        print("TEST FAILED:", error)

    finally:
        # Clean up the test user
        if new_user is not None:
            user = user_repository.get_by_id(db, new_user.id)

            if user:
                user_repository.delete(db, user)
                db.commit()
                print("CLEANUP: Test user deleted")

        db.close()


if __name__ == "__main__":
    test_user_service()