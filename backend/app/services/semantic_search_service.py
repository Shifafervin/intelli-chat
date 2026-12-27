from uuid import UUID
from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import generate_embedding


def semantic_search(
    db: Session,
    query_text: str,
    user_id: str,
    top_k: int = 5
):
    if not query_text.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    # Step 1: Convert search query into an embedding
    query_embedding = generate_embedding(query_text)

    # Step 2: Calculate cosine distance
    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    # Step 3: Find the most similar chunks
    results = (
        db.query(DocumentChunk, Document, distance)
        .join(
            Document,
            Document.id == DocumentChunk.document_id
        )
        .filter(
            Document.user_id == UUID(user_id),
            Document.status == "completed"
        )
        .order_by(distance)
        .limit(top_k)
        .all()
    )

    # Step 4: Format search results
    search_results = []

    for chunk, document, chunk_distance in results:
        search_results.append({
            "document_id": str(document.id),
            "filename": document.filename,
            "chunk_id": str(chunk.id),
            "content": chunk.content,
            "similarity": round(
                1 - float(chunk_distance), 4
            )
        })

    return search_results