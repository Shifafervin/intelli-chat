import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.message import MessageCreate, MessageResponse
from app.services.message_service import message_service
from app.services.conversation_service import conversation_service
from app.core.jwt import get_current_user_id


router = APIRouter(
    prefix="/conversations/{conversation_id}/messages",
    tags=["Messages"]
)


@router.post(
    "/",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED
)
def create_message(
    conversation_id: uuid.UUID,
    data: MessageCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)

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

    return message_service.create_message(
        db=db,
        conversation_id=conversation_id,
        role="user",
        content=data.content
    )


@router.get("/", response_model=list[MessageResponse])
def get_messages(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)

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

    return message_service.get_conversation_messages(
        db=db,
        conversation_id=conversation_id
    )