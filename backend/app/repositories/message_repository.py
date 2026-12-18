from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Message


class MessageRepository:

    def create(self, db: Session, message: Message):
        db.add(message)
        db.flush()
        return message

    def get_all_by_conversation(
        self,
        db: Session,
        conversation_id: UUID
    ):
        return db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        ).all()

    def get_recent_by_conversation(
        self,
        db: Session,
        conversation_id: UUID,
        limit: int = 20
    ):
        if limit <= 0:
            raise ValueError("Limit must be greater than zero")

        messages = db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        ).all()

        return list(reversed(messages))

    def get_by_id(
        self,
        db: Session,
        message_id: UUID
    ):
        return db.scalar(
            select(Message).where(Message.id == message_id)
        )


message_repository = MessageRepository()