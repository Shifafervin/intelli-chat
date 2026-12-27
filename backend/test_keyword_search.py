from app.database.connection import SessionLocal
from app.models.user import User
from app.services.keyword_search_service import keyword_search

db = SessionLocal()

try:
    user = db.query(User).first()

    if not user:
        raise Exception("No user found.")

    results = keyword_search(
        db=db,
        query_text="PostgreSQL Gemini",
        user_id=str(user.id),
        top_k=5
    )

    print("\nKeyword Search Results:")

    for result in results:
        print("\nFilename:", result["filename"])
        print("Content:", result["content"])
        print("Score:", result["score"])

    print("\nTotal results:", len(results))

finally:
    db.close()