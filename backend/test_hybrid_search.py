from app.database.connection import SessionLocal
from app.models.user import User
from app.services.hybrid_search_service import hybrid_search

db = SessionLocal()

try:
    user = db.query(User).first()

    if not user:
        raise Exception("No user found.")

    results = hybrid_search(
        db=db,
        query_text="PostgreSQL stores documents and vector embeddings",
        user_id=str(user.id),
        top_k=5
    )

    print("\nHybrid Search Results:")

    for result in results:
        print("\nFilename:", result["filename"])
        print("Content:", result["content"])

        print("Semantic Similarity:", result["similarity"])
        print("Keyword Score:", result["keyword_score"])
        print("RRF Score:", result["rrf_score"])

    print("\nTotal results:", len(results))

finally:
    db.close()