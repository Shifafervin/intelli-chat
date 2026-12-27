from uuid import UUID
from sqlalchemy.orm import Session
from app.models import Message
from app.repositories.message_repository import message_repository


class MessageService:

    def create_message(
        self,
        db: Session,
        conversation_id: UUID,
        role: str,
        content: str,
        metadata_json: dict | None = None
    ):
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            metadata_json=metadata_json or {}
        )

        try:
            message_repository.create(db, message)

            db.commit()
            db.refresh(message)

            return message

        except Exception:
            db.rollback()
            raise

    def get_conversation_messages(
        self,
        db: Session,
        conversation_id: UUID
    ):
        return message_repository.get_all_by_conversation(
            db=db,
            conversation_id=conversation_id
        )

    def get_message(
        self,
        db: Session,
        message_id: UUID
    ):
        return message_repository.get_by_id(
            db=db,
            message_id=message_id
        )


message_service = MessageService()
