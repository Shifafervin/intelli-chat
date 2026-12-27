import logging
from pathlib import Path
from uuid import UUID, uuid4
import zipfile
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database.connection import get_db
from app.core.jwt import get_current_user_id
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.tasks.document_tasks import process_document

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

UPLOAD_DIR = Path("uploads")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".json"
}

ALLOWED_MIME_TYPES = {
    ".pdf": {
        "application/pdf",
        "application/octet-stream"
    },
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream"
    },
    ".txt": {
        "text/plain",
        "application/octet-stream"
    },
    ".md": {
        "text/markdown",
        "text/x-markdown",
        "text/plain",
        "application/octet-stream"
    },
    ".json": {
        "application/json",
        "text/plain",
        "application/octet-stream"
    }
}


def validate_file(file_path: Path, extension: str, content_type: str | None):
    # Validate declared MIME type
    allowed_types = ALLOWED_MIME_TYPES[extension]

    if content_type and content_type.lower() not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid MIME type for the uploaded file."
        )

    # Read actual file content
    with file_path.open("rb") as uploaded_file:
        file_content = uploaded_file.read()

    # Validate PDF signature
    if extension == ".pdf":
        if b"%PDF-" not in file_content[:1024]:
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

    # Validate DOCX signature and internal structure
    elif extension == ".docx":
        if not file_content.startswith(b"PK"):
            raise HTTPException(
                status_code=400,
                detail="Invalid DOCX file."
            )

        try:
            with zipfile.ZipFile(file_path, "r") as docx_file:
                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required_files.issubset(set(docx_file.namelist())):
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid DOCX document structure."
                    )

                if docx_file.testzip() is not None:
                    raise HTTPException(
                        status_code=400,
                        detail="Corrupted DOCX file."
                    )

        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=400,
                detail="Invalid DOCX file."
            )

    # Validate text-based formats
    elif extension in {".txt", ".md", ".json"}:

        if b"\x00" in file_content:
            raise HTTPException(
                status_code=400,
                detail="Invalid text file."
            )

        try:
            decoded_content = file_content.decode("utf-8-sig")

        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="File must use UTF-8 encoding."
            )

        # Validate JSON syntax
        if extension == ".json":
            import json

            try:
                json.loads(decoded_content)

            except json.JSONDecodeError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid JSON file."
                )

@router.get("/")
def get_documents(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_uuid = UUID(user_id)

    documents = (
        db.query(Document)
        .filter(Document.user_id == user_uuid)
        .order_by(desc(Document.created_at))
        .all()
    )

    return [
        {
            "id": str(document.id),
            "filename": document.filename,
            "file_type": document.file_type,
            "file_size": document.file_size,
            "status": document.status,
            "created_at": document.created_at
        }
        for document in documents
    ]

@router.get("/{document_id}/preview")
def preview_document(
    document_id: UUID,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_uuid = UUID(user_id)

    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_uuid
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )

    extracted_text = "\n\n".join(
        chunk.content for chunk in chunks
    )

    return {
        "id": str(document.id),
        "filename": document.filename,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "status": document.status,
        "created_at": document.created_at,
        "content": extracted_text
    }

@router.get("/{document_id}/download")
def download_document(
    document_id: UUID,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_uuid = UUID(user_id)

    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_uuid
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = Path(document.file_path)

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Original document file not found."
        )

    return FileResponse(
        path=file_path,
        filename=document.filename,
        media_type="application/octet-stream"
    )

@router.delete("/{document_id}", status_code=200)
def delete_document(
    document_id: UUID,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_uuid = UUID(user_id)

    document = (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_uuid
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = Path(document.file_path)

    try:
        db.delete(document)
        db.commit()

        # Delete the original uploaded file
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            logger.exception(
                "Failed to delete original document file: %s",
                file_path
            )

        return {
            "message": "Document deleted successfully.",
            "document_id": str(document_id)
        }

    except Exception:
        db.rollback()
        logger.exception("DOCUMENT DELETION FAILED")

        raise HTTPException(
            status_code=500,
            detail="Unable to delete document."
        )
@router.post("/upload", status_code=201)
def upload_document(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_uuid = UUID(user_id)

    original_filename = Path(file.filename or "").name

    if not original_filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename."
        )

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
           detail="Only PDF, DOCX, TXT, Markdown and JSON files are allowed."
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / stored_filename

    document_saved = False

    try:
        file_size = 0

        with file_path.open("wb") as destination:
            while True:
                content = file.file.read(1024 * 1024)

                if not content:
                    break

                file_size += len(content)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size must not exceed 10 MB."
                    )

                destination.write(content)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )
        validate_file(
            file_path=file_path,
            extension=extension,
            content_type=file.content_type
        )

        document = Document(
            user_id=user_uuid,
            filename=original_filename,
            file_type=extension.lstrip("."),
            file_path=str(file_path.resolve()),
            file_size=file_size,
            status="pending"
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        document_saved = True

        process_document.delay(str(document.id))

        return {
            "message": "Document uploaded successfully. Processing started.",
            "document_id": str(document.id),
            "status": "pending"
        }

    except HTTPException:
        if not document_saved:
            file_path.unlink(missing_ok=True)
        raise

    except Exception:
        logger.exception("DOCUMENT UPLOAD FAILED")
        db.rollback()

        if not document_saved:
            file_path.unlink(missing_ok=True)
        else:
            saved_document = db.get(Document, document.id)

            if saved_document:
                saved_document.status = "failed"
                db.commit()

        raise HTTPException(
            status_code=500,
            detail="Document upload or task dispatch failed."
        )

    finally:
        file.file.close()
