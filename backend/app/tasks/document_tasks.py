from uuid import UUID

from app.core.celery_app import celery_app
from app.database.connection import SessionLocal
from app.models.document import Document
from app.services.ingestion_service import ingest_document


@celery_app.task(
    bind=True,
    name="app.tasks.document_tasks.process_document",
    autoretry_for=(Exception,),
    dont_autoretry_for=(ValueError,),
    retry_kwargs={"max_retries": 3},
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
)
def process_document(self, document_id: str):
    db = SessionLocal()

    try:
        document = db.get(Document, UUID(document_id))

        if document is None:
            raise ValueError(f"Document {document_id} not found.")

        result = ingest_document(db, document)
        return result

    except Exception as exc:
        db.rollback()

        # Mark as failed only when retries are exhausted,
        # or when the exception is not eligible for retry.
        retries_exhausted = (
            self.request.retries >= self.max_retries
        )
        should_mark_failed = (
            isinstance(exc, ValueError) or retries_exhausted
        )

        if should_mark_failed:
            failed_document = db.get(Document, UUID(document_id))

            if failed_document:
                failed_document.status = "failed"
                db.commit()

        raise

    finally:
        db.close()