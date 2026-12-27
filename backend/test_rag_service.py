import asyncio

from app.database.connection import SessionLocal
from app.models.document import Document
from app.services.rag_service import rag_service


async def main():
    db = SessionLocal()

    try:
        # Find the uploaded sample document
        document = (
            db.query(Document)
            .filter(Document.filename == "sample.txt")
            .first()
        )

        if not document:
            print("sample.txt not found in database.")
            return

        # Ask a question about the document
        result = await rag_service.generate_rag_response(
            db=db,
            query="What technologies does IntelliChat use?",
            user_id=str(document.user_id),
            top_k=5
        )

        print("\nRAG RESPONSE:")
        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())