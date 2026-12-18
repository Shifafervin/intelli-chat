import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import User

class UserRepository:

    # READ: Find user by ID
    def get_by_id(
        self,
        db: Session,
        user_id: uuid.UUID
    ):
        return db.scalar(
            select(User).where(User.id == user_id)
        )

    
    def get_by_email(
        self,
        db: Session,
        email: str
    ):
        return db.scalar(
            select(User).where(User.email == email)
        )

    
    def create(
        self,
        db: Session,
        user: User
    ):
        db.add(user)
        db.flush()

        return user

    
    def update(
        self,
        db: Session,
        user: User,
        **updates
    ):
        for key, value in updates.items():
            setattr(user, key, value)

        db.flush()

        return user

    def delete(
        self,
        db: Session,
        user: User
    ):
        db.delete(user)
        db.flush()


user_repository = UserRepository()