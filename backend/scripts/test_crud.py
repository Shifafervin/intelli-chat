import uuid

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models import User


def test_user_crud():

    db = SessionLocal()

    try:
        # CREATE
        unique_id = uuid.uuid4().hex[:8]

        new_user = User(
            email=f"demo_{unique_id}@example.com",
            username=f"demo_{unique_id}",
            hashed_password="demo_hash_not_for_authentication"
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        print("CREATE:", new_user.id, new_user.email)

        # READ
        user = db.scalar(
            select(User).where(User.id == new_user.id)
        )

        print("READ:", user.username)

        # UPDATE
        user.username = f"updated_{unique_id}"

        db.commit()
        db.refresh(user)

        print("UPDATE:", user.username)

        # DELETE
        db.delete(user)
        db.commit()

        print("DELETE: User deleted successfully")

    except Exception as error:
        db.rollback()
        print("ERROR:", error)

    finally:
        db.close()


if __name__ == "__main__":
    test_user_crud()