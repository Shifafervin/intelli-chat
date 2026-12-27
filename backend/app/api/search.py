from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.jwt import get_current_user_id
from app.schemas.search import SearchRequest, SearchResponse, SearchResult
from app.services.hybrid_search_service import hybrid_search

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


@router.post("/", response_model=SearchResponse)
def search_documents(
    search_data: SearchRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    try:
        results = hybrid_search(
            db=db,
            query_text=search_data.query,
            user_id=user_id,
            top_k=search_data.top_k
        )

        return SearchResponse(
            query=search_data.query,
            total_results=len(results),
            results=[
                SearchResult(
                    document_id=result["document_id"],
                    filename=result["filename"],
                    chunk_id=result["chunk_id"],
                    content=result["content"],
                    similarity=result.get("similarity", 0.0)
                )
                for result in results
            ]
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )