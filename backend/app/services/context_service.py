from uuid import UUID
from sqlalchemy.orm import Session

from app.repositories.message_repository import message_repository
from app.services.llm_service import llm_service
from app.core.config import settings


class ContextService:

    async def get_conversation_context(
        self,
        db: Session,
        conversation_id: UUID,
        additional_message: dict | None = None
    ):

        # 1. Retrieve all conversation messages
        messages = message_repository.get_all_by_conversation(
            db=db,
            conversation_id=conversation_id
        )

        # 2. Prepare the new message if provided
        selected_messages = []

        if additional_message is not None:

            token_count = await llm_service.count_tokens(
                messages=[additional_message]
            )

            if token_count > settings.MAX_CONTEXT_TOKENS:
                raise ValueError(
                    "The new message exceeds the available context token budget."
                )

            selected_messages.append(additional_message)

        for message in reversed(messages):

            current_message = {
                "role": message.role,
                "content": message.content
            }

            # Add the older message to the selected context
            candidate_messages = [
                current_message
            ] + list(reversed(selected_messages))

            # 3. Count tokens in the candidate context
            token_count = await llm_service.count_tokens(
                messages=candidate_messages
            )

            # 4. Stop if the token budget is exceeded
            if token_count > settings.MAX_CONTEXT_TOKENS:

                if not selected_messages:
                    raise ValueError(
                        "The latest message exceeds the available context token budget."
                    )

                break

            selected_messages.append(current_message)

        # 5. Return messages in chronological order
        return list(reversed(selected_messages))


context_service = ContextService()