from sqlalchemy.orm import Session
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.document_processing_service import extract_text
from app.services.chunking_service import split_text
from app.services.embedding_service import generate_embeddings


def ingest_document(db: Session, document: Document):
    try:
        document.status = "processing"
        db.commit()

        # Step 1: Extract text
        text = extract_text(
            document.file_path,
            document.file_type
        )

        # Step 2: Split text into chunks
        chunks = split_text(text)

        if not chunks:
            raise ValueError("No text chunks generated.")

        # Step 3: Generate embeddings
        embeddings = generate_embeddings(chunks)

        # Validate embedding count
        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of embeddings does not match number of chunks."
            )

        # Step 4: Delete old chunks for this document
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document.id
        ).delete(synchronize_session=False)

        # Step 5: Store the new chunks and embeddings
        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    content=chunk,
                    chunk_index=index,
                    embedding=embedding
                )
            )

        document.status = "completed"

        db.commit()

        return {
            "document_id": str(document.id),
            "status": document.status,
            "total_chunks": len(chunks)
        }

    except Exception:
        db.rollback()
        raise