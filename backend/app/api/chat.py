import uuid
import logging
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.limiter import limiter
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.jwt import get_current_user_id

from app.models.token_usage import TokenUsage

from app.schemas.chat import ChatRequest, ChatResponse

from app.services.conversation_service import conversation_service
from app.services.message_service import message_service
from app.services.context_service import context_service
from app.services.llm_service import llm_service
from fastapi.responses import StreamingResponse
import json
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/conversations/{conversation_id}/chat",
    tags=["Chat"]
)


@router.post("/", response_model=ChatResponse)
@limiter.limit("10/minute")
async def chat(
    request: Request,
    conversation_id: uuid.UUID,
    data: ChatRequest,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)

    # 1. Verify conversation ownership
    conversation = conversation_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=user_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # 2. Save the user's message
    user_message = message_service.create_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=data.content
    )
    # Update conversation activity
    conversation_service.update_conversation_activity(
        db=db,
        conversation=conversation
    )

    # 3. Retrieve conversation history
    messages = context_service.get_conversation_context(
        db=db,
        conversation_id=conversation_id,
        limit=20
    )

    # 4. Send conversation history to Gemini
    try:
        result = await llm_service.generate_response(
            messages=messages
        )

    except Exception:
        logger.exception("Gemini response generation failed")

        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable"
        )

    # 5. Save Gemini's response
    assistant_message = message_service.create_message(
        db=db,
        conversation_id=conversation_id,
        role="assistant",
        content=result["response"]
    )

    # 6. Record token usage
    usage = TokenUsage(
        user_id=user_id,
        conversation_id=conversation_id,
        message_id=assistant_message.id,
        model=result["model"],
        prompt_tokens=result["prompt_tokens"],
        completion_tokens=result["completion_tokens"],
        total_tokens=result["total_tokens"],
        estimated_cost=Decimal("0"),
        metadata_json={
            "cost_status": "not_calculated"
        }
    )

    try:
        db.add(usage)
        db.commit()

    except Exception:
        db.rollback()
        logger.exception("Failed to save token usage")
        raise HTTPException(
            status_code=500,
            detail="Failed to record token usage"
        )

    # 7. Return the complete chat response
    return {
        "conversation_id": conversation_id,
        "user_message": user_message,
        "assistant_message": assistant_message,
        "model": result["model"],
        "prompt_tokens": result["prompt_tokens"],
        "completion_tokens": result["completion_tokens"],
        "total_tokens": result["total_tokens"]
    }

@router.post("/stream")
@limiter.limit("10/minute")
async def stream_chat(
    request: Request,
    conversation_id: uuid.UUID,
    data: ChatRequest,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):

    user_id = uuid.UUID(current_user_id)

    # 1. Verify conversation ownership
    conversation = conversation_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=user_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    # Check whether this is the first message
    existing_messages = context_service.get_conversation_context(
        db=db,
        conversation_id=conversation_id,
        limit=1
    )

    is_first_message = len(existing_messages) == 0

    # 2. Save user message
    message_service.create_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=data.content
    )
    # Update conversation activity
    conversation_service.update_conversation_activity(
        db=db,
        conversation=conversation
    )

    # 3. Retrieve conversation context
    messages = context_service.get_conversation_context(
        db=db,
        conversation_id=conversation_id,
        limit=20
    )

    # 4. Stream AI response
    async def generate():

        full_response = ""
        usage_data = None

        # Capture token usage from Gemini
        def capture_usage(usage):
            nonlocal usage_data
            usage_data = usage

        try:
            async for chunk in llm_service.stream_response(
                messages,
                on_usage=capture_usage
            ):

                full_response += chunk

                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

            # Save complete assistant response
            assistant_message = message_service.create_message(
                db=db,
                conversation_id=conversation_id,
                role="assistant",
                content=full_response
            )

            # Generate a semantic title for the first message
            if is_first_message:
                try:
                    generated_title = await llm_service.generate_title(
                        data.content
                    )

                    conversation_service.update_conversation_title(
                        db=db,
                        conversation=conversation,
                        title=generated_title
                    )

                    yield f"data: {json.dumps({'title': generated_title})}\n\n"

                except Exception:
                    logger.exception("Conversation title generation failed")

            # Save token usage if Gemini provided metadata
            if usage_data is not None:

                usage = TokenUsage(
                    user_id=user_id,
                    conversation_id=conversation_id,
                    message_id=assistant_message.id,
                    model=settings.GEMINI_MODEL,
                    prompt_tokens=usage_data["prompt_tokens"],
                    completion_tokens=usage_data["completion_tokens"],
                    total_tokens=usage_data["total_tokens"],
                    estimated_cost=Decimal("0"),
                    metadata_json={
                        "cost_status": "free_tier_no_charge"
                    }
                )

                try:
                    db.add(usage)
                    db.commit()

                except Exception:
                    db.rollback()
                    logger.exception("Failed to save streaming token usage")

            else:
                logger.warning("Gemini did not provide streaming usage metadata")

            yield f"data: {json.dumps({'done': True, 'message_id': str(assistant_message.id)})}\n\n"

        except Exception:
            logger.exception("Streaming AI response failed")

            yield f"data: {json.dumps({'error': 'AI service is temporarily unavailable'})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )