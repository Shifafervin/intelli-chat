from app.database.connection import SessionLocal
from app.models.user import User
from app.services.semantic_search_service import semantic_search

db = SessionLocal()

try:
    user = db.query(User).first()

    if not user:
        raise Exception("No user found.")

    results = semantic_search(
        db=db,
        query_text="What technologies does IntelliChat use?",
        user_id=str(user.id),
        top_k=5
    )

    print("\nSemantic Search Results:")

    for result in results:
        print("\nFilename:", result["filename"])
        print("Content:", result["content"])
        print("Similarity:", result["similarity"])

finally:
    db.close()
