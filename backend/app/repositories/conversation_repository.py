import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Conversation


class ConversationRepository:

    # Create a conversation
    def create(self, db: Session, conversation: Conversation):
        db.add(conversation)
        db.flush()
        return conversation

    # Get all conversations belonging to a user
    def get_all_by_user(
        self,
        db: Session,
        user_id: uuid.UUID
    ):
        return db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        ).all()

    # Get one conversation belonging to a specific user
    def get_by_id_and_user(
        self,
        db: Session,
        conversation_id: uuid.UUID,
        user_id: uuid.UUID
    ):
        return db.scalar(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            )
        )

    # Update a conversation
    def update(
        self,
        db: Session,
        conversation: Conversation,
        **updates
    ):
        for key, value in updates.items():
            setattr(conversation, key, value)

        db.flush()
        return conversation

    # Delete a conversation
    def delete(self, db: Session, conversation: Conversation):
        db.delete(conversation)
        db.flush()


conversation_repository = ConversationRepository()