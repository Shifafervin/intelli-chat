from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk


# Common technical abbreviations
QUERY_EXPANSIONS = {
    "reciprocal rank fusion": "RRF",
}


def expand_query(query_text: str) -> str:

    expanded_query = query_text
    normalized_query = query_text.lower()

    for phrase, abbreviation in QUERY_EXPANSIONS.items():

        if phrase in normalized_query:
            if abbreviation.lower() not in normalized_query:
                expanded_query = (
                    f"({query_text}) OR {abbreviation}"
                )

    return expanded_query


def keyword_search(
    db: Session,
    query_text: str,
    user_id: str,
    top_k: int = 5
):
    if not query_text.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    # Expand query with known abbreviations
    expanded_query = expand_query(query_text)

    search_query = func.websearch_to_tsquery(
        "english",
        expanded_query
    )

    rank = func.ts_rank(
        DocumentChunk.search_vector,
        search_query
    ).label("rank")

    results = (
        db.query(DocumentChunk, Document, rank)
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .filter(
            Document.user_id == UUID(user_id),
            Document.status == "completed",
            DocumentChunk.search_vector.op("@@")(search_query)
        )
        .order_by(rank.desc())
        .limit(top_k)
        .all()
    )

    return [
        {
            "document_id": str(document.id),
            "filename": document.filename,
            "chunk_id": str(chunk.id),
            "content": chunk.content,
            "score": float(score)
        }
        for chunk, document, score in results
    ]