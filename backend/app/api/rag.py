from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.jwt import get_current_user_id
from app.schemas.rag import RAGRequest, RAGResponse, RAGSource
from app.services.rag_service import rag_service
from uuid import UUID


from app.repositories.conversation_repository import conversation_repository
router = APIRouter(
    prefix="/rag",
    tags=["RAG"]
)


@router.post("/ask", response_model=RAGResponse)
async def ask_documents(
    request: RAGRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):

    # Verify conversation ownership
    if request.conversation_id:
        conversation = conversation_repository.get_by_id_and_user(
            db=db,
            conversation_id=request.conversation_id,
            user_id=UUID(user_id)
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )
    try:
        result = await rag_service.generate_rag_response(
            db=db,
            query=request.query,
            user_id=user_id,
            top_k=request.top_k,
            conversation_id=request.conversation_id
        )
        return RAGResponse(
            answer=result["answer"],
            topic=result["topic"],
            sources=[
                RAGSource(**source)
                for source in result["sources"]
            ],
            model=result["model"],
            prompt_tokens=result["prompt_tokens"],
            completion_tokens=result["completion_tokens"],
            total_tokens=result["total_tokens"]
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )