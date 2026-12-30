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

        # 1. Get the available input token budget
        input_token_budget = settings.MAX_CONTEXT_TOKENS

        if input_token_budget <= 0:
            raise RuntimeError(
                "Invalid context configuration. "
                "Input token budget must be greater than zero."
            )

        if input_token_budget <= 0:
            raise RuntimeError(
                "Invalid context configuration. "
                "Input token budget must be greater than zero."
            )

        # 2. Retrieve conversation history
        messages = message_repository.get_all_by_conversation(
            db=db,
            conversation_id=conversation_id
        )

        selected_messages = []

        # 3. Validate the new message
        if additional_message is not None:

            token_count = await llm_service.count_tokens(
                messages=[additional_message]
            )

            if token_count > input_token_budget:
                raise ValueError(
                    "The new message exceeds the available input token budget."
                )

            selected_messages.append(additional_message)

        # 4. Select recent messages within the token budget
        for message in reversed(messages):

            current_message = {
                "role": message.role,
                "content": message.content
            }

            candidate_messages = (
                [current_message]
                + list(reversed(selected_messages))
            )

            token_count = await llm_service.count_tokens(
                messages=candidate_messages
            )

            if token_count > input_token_budget:

                if not selected_messages:
                    raise ValueError(
                        "The latest message exceeds the available "
                        "input token budget."
                    )

                break

            selected_messages.append(current_message)

        # 5. Return messages in chronological order
        return list(reversed(selected_messages))


context_service = ContextService()