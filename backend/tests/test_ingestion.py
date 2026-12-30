from app.models.user import User
from app.models.document import Document
from app.models.document_chunk import DocumentChunk

def test_successful_document_ingestion(db_session, monkeypatch):

    # Import the ingestion service
    from app.services import ingestion_service

    # Mock text extraction
    monkeypatch.setattr(
        ingestion_service,
        "extract_text",
        lambda file_path, file_type: "Sample document content"
    )

    # Mock chunking
    monkeypatch.setattr(
        ingestion_service,
        "split_text",
        lambda text: ["First chunk", "Second chunk"]
    )

    # Mock embedding generation
    monkeypatch.setattr(
        ingestion_service,
        "generate_embeddings",
        lambda chunks: [
            [0.1] * 384,
            [0.2] * 384
        ]
    )

    # Create a test user
    user = User(
        email="ingestion@test.com",
        username="ingestion_test",
        hashed_password="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    # Create a test document
    document = Document(
        user_id=user.id,
        filename="sample.txt",
        file_type="txt",
        file_path="sample.txt",
        file_size=100,
        status="pending"
    )

    db_session.add(document)
    db_session.flush()

    # Execute ingestion
    result = ingestion_service.ingest_document(
        db_session,
        document
    )

    # Verify the result
    assert result["status"] == "completed"
    assert result["total_chunks"] == 2

    # Verify chunks were stored
    stored_chunks = (
        db_session.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document.id)
        .all()
    )

    assert len(stored_chunks) == 2

    # Verify embedding dimensions
    assert len(stored_chunks[0].embedding) == 384

def test_embedding_count_mismatch(db_session, monkeypatch):

    from app.services import ingestion_service

    monkeypatch.setattr(
        ingestion_service,
        "extract_text",
        lambda file_path, file_type: "Sample content"
    )

    monkeypatch.setattr(
        ingestion_service,
        "split_text",
        lambda text: ["Chunk 1", "Chunk 2"]
    )

    # Return only one embedding for two chunks
    monkeypatch.setattr(
        ingestion_service,
        "generate_embeddings",
        lambda chunks: [[0.1] * 384]
    )

    user = User(
        email="mismatch@test.com",
        username="mismatch_test",
        hashed_password="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    document = Document(
        user_id=user.id,
        filename="mismatch.txt",
        file_type="txt",
        file_path="mismatch.txt",
        file_size=100,
        status="pending"
    )

    db_session.add(document)
    db_session.flush()

    import pytest

    with pytest.raises(
        ValueError,
        match="Number of embeddings does not match"
    ):
        ingestion_service.ingest_document(db_session, document)

    assert document.status == "processing"

    assert db_session.query(DocumentChunk).filter(
        DocumentChunk.document_id == document.id
    ).count() == 0    

def test_empty_chunks_raise_error(db_session, monkeypatch):

    from app.services import ingestion_service

    monkeypatch.setattr(
        ingestion_service,
        "extract_text",
        lambda file_path, file_type: ""
    )

    monkeypatch.setattr(
        ingestion_service,
        "split_text",
        lambda text: []
    )

    user = User(
        email="empty@test.com",
        username="empty_test",
        hashed_password="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    document = Document(
        user_id=user.id,
        filename="empty.txt",
        file_type="txt",
        file_path="empty.txt",
        file_size=0,
        status="pending"
    )

    db_session.add(document)
    db_session.flush()

    import pytest

    with pytest.raises(
        ValueError,
        match="No text chunks generated"
    ):
        ingestion_service.ingest_document(db_session, document)

    assert document.status == "processing"

    assert db_session.query(DocumentChunk).filter(
        DocumentChunk.document_id == document.id
    ).count() == 0    


def test_embedding_failure_rolls_back_chunks(db_session, monkeypatch):

    from app.services import ingestion_service
    import pytest

    monkeypatch.setattr(
        ingestion_service,
        "extract_text",
        lambda file_path, file_type: "Sample content"
    )

    monkeypatch.setattr(
        ingestion_service,
        "split_text",
        lambda text: ["Chunk 1", "Chunk 2"]
    )

    def mock_embeddings(chunks):
        raise RuntimeError("Embedding generation failed")

    monkeypatch.setattr(
        ingestion_service,
        "generate_embeddings",
        mock_embeddings
    )

    user = User(
        email="rollback@test.com",
        username="rollback_test",
        hashed_password="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    document = Document(
        user_id=user.id,
        filename="rollback.txt",
        file_type="txt",
        file_path="rollback.txt",
        file_size=100,
        status="pending"
    )

    db_session.add(document)
    db_session.flush()

    document_id = document.id

    with pytest.raises(
        RuntimeError,
        match="Embedding generation failed"
    ):
        ingestion_service.ingest_document(db_session, document)

    # Verify transaction rollback
    failed_document = db_session.query(Document).filter(
        Document.id == document_id
    ).one_or_none()

    assert failed_document is not None
    assert failed_document.status == "processing"
    assert db_session.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).count() == 0    