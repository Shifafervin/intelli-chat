import uuid

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.conversation import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse
)
from app.services.conversation_service import conversation_service
from app.core.jwt import get_current_user_id


router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_conversation(
    data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)

    return conversation_service.create_conversation(
        db=db,
        user_id=user_id,
        title=data.title
    )


@router.get("/", response_model=list[ConversationResponse])
def get_conversations(
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)

    return conversation_service.get_user_conversations(
        db=db,
        user_id=user_id
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(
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

    return conversation


@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(
    conversation_id: uuid.UUID,
    data: ConversationUpdate,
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

    return conversation_service.update_conversation_title(
        db=db,
        conversation=conversation,
        title=data.title
    )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user_id: str = Depends(get_current_user_id)
):
    user_id = uuid.UUID(current_user_id)
    print("DELETE CONVERSATION ID:", conversation_id)
    print("AUTHENTICATED USER ID:", user_id)

    conversation = conversation_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=user_id
    )
    print("FOUND CONVERSATION:", conversation)

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    conversation_service.delete_conversation(
        db=db,
        conversation=conversation
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

