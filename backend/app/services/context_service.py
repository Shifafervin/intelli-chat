from uuid import UUID
from sqlalchemy.orm import Session
from app.repositories.message_repository import message_repository


class ContextService:

    def get_conversation_context(
        self,
        db: Session,
        conversation_id: UUID,
        limit: int = 20
    ):
        messages = message_repository.get_recent_by_conversation(
            db=db,
            conversation_id=conversation_id,
            limit=limit
        )

        return [
            {
                "role": message.role,
                "content": message.content
            }
            for message in messages
        ]


context_service = ContextService()