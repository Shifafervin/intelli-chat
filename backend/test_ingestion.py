from pathlib import Path
from app.database.connection import SessionLocal
from app.models.user import User
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.ingestion_service import ingest_document


db = SessionLocal()

try:
    # Create a sample document
    file_path = Path("sample.txt").resolve()

    file_path.write_text(
        """
        IntelliChat is an AI chatbot application.
        It uses Retrieval Augmented Generation.
        PostgreSQL stores documents and vector embeddings.
        Gemini generates responses using retrieved context.
        """,
        encoding="utf-8"
    )

    # Get an existing user
    user = db.query(User).first()

    if not user:
        raise Exception("No user found. Register a user first.")

    # Create document record
    document = Document(
        user_id=user.id,
        filename="sample.txt",
        file_type="txt",
        file_path=str(file_path),
        file_size=file_path.stat().st_size,
        status="pending"
    )

    db.add(document)
    db.commit()
    db.refresh(document)

    # Run ingestion
    result = ingest_document(db, document)

    print("Ingestion result:", result)

    # Verify stored chunks
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document.id)
        .all()
    )

    print("Stored chunks:", len(chunks))

    if chunks:
        print("First chunk:", chunks[0].content)
        print("Embedding dimensions:", len(chunks[0].embedding))

finally:
    db.close()