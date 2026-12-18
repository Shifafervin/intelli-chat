import uuid

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Conversation
from app.repositories.conversation_repository import conversation_repository


class ConversationService:

    def create_conversation(
        self,
        db: Session,
        user_id: uuid.UUID,
        title: str
    ):
        conversation = Conversation(
            user_id=user_id,
            title=title
        )

        try:
            conversation_repository.create(db, conversation)

            db.commit()
            db.refresh(conversation)

            return conversation

        except Exception:
            db.rollback()
            raise

    def get_user_conversations(
        self,
        db: Session,
        user_id: uuid.UUID
    ):
        return conversation_repository.get_all_by_user(
            db=db,
            user_id=user_id
        )

    def get_conversation(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        user_id: uuid.UUID
    ):
        return conversation_repository.get_by_id_and_user(
            db=db,
            conversation_id=conversation_id,
            user_id=user_id
        )

        # Update conversation activity timestamp
    def update_conversation_activity(
        self,
        db: Session,
        conversation: Conversation
    ):
        try:
            conversation_repository.update(
                db,
                conversation,
                updated_at=datetime.now(timezone.utc)
            )

            db.commit()
            db.refresh(conversation)

            return conversation

        except Exception:
            db.rollback()
            raise

    def update_conversation_title(
        self,
        db: Session,
        conversation: Conversation,
        title: str
    ):
        try:
            conversation_repository.update(
                db,
                conversation,
                title=title,
                updated_at=datetime.now(timezone.utc)
            )

            db.commit()
            db.refresh(conversation)

            return conversation

        except Exception:
            db.rollback()
            raise

    def delete_conversation(
        self,
        db: Session,
        conversation: Conversation
    ):
        try:
            conversation_repository.delete(db, conversation)
            db.commit()

        except Exception:
            db.rollback()
            raise


conversation_service = ConversationService()