from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.models import User
from app.repositories.user_repository import user_repository
from app.core.security import verify_password

class UserService:

    def register_user(
        self,
        db: Session,
        email: str,
        username: str,
        hashed_password: str
    ):

        existing_user = user_repository.get_by_email(
            db,
            email
        )

        if existing_user:
            raise ValueError("Email already registered")

        new_user = User(
            email=email,
            username=username,
            hashed_password=hashed_password
        )

        try:
            user_repository.create(db, new_user)

            db.commit()

            db.refresh(new_user)

            return new_user

        except IntegrityError:
            db.rollback()
            raise ValueError(
                "Email or username already exists"
            )

        except Exception:
            db.rollback()
            raise

    def get_user(
        self,
        db: Session,
        user_id
    ):

        return user_repository.get_by_id(
            db,
            user_id
        )

    def authenticate_user(
        self,
        db: Session,
        email: str,
        password: str
    ):

        user = user_repository.get_by_email(db, email)

        if not user:
            return None

        if not verify_password(password, user.hashed_password):
            return None

        if not user.is_active:
            return None

        return user

user_service = UserService()