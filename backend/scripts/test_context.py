from sqlalchemy import select,func

from app.database.connection import SessionLocal
from app.models import Conversation
from app.services.context_service import context_service


def test_conversation_context():

    db = SessionLocal()

    try:
        # Get the most recently updated conversation
        conversation = db.scalar(
            select(Conversation)
            .join(Conversation.messages)
            .group_by(Conversation.id)
            .order_by(func.max(Conversation.updated_at).desc())
            .limit(1)
        )

        if conversation is None:
            print("No conversations found. Create one first.")
            return

        # Retrieve the latest 5 messages
        context = context_service.get_conversation_context(
            db=db,
            conversation_id=conversation.id,
            limit=1
        )

        print("\nConversation ID:", conversation.id)
        print("\nRetrieved messages:", len(context))

        for message in context:
            print(f"\n{message['role']}: {message['content']}")

    finally:
        db.close()


if __name__ == "__main__":
    test_conversation_context()