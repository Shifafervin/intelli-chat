from sqlalchemy.orm import Session
from app.services.semantic_search_service import semantic_search
from app.services.keyword_search_service import keyword_search


def hybrid_search(
    db: Session,
    query_text: str,
    user_id: str,
    top_k: int = 5
):
    if not query_text.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    # Retrieve more candidates before final ranking
    candidate_k = max(top_k * 2, 10)

    semantic_results = semantic_search(
        db=db,
        query_text=query_text,
        user_id=user_id,
        top_k=candidate_k
    )

    keyword_results = keyword_search(
        db=db,
        query_text=query_text,
        user_id=user_id,
        top_k=candidate_k
    )

    # Reciprocal Rank Fusion
    rrf_k = 60
    combined_results = {}

    for results in (semantic_results, keyword_results):

        for rank, result in enumerate(results, start=1):

            chunk_id = result["chunk_id"]

            if chunk_id not in combined_results:
                combined_results[chunk_id] = {
                    **result,
                    "similarity": None,
                    "keyword_score": None,
                    "rrf_score": 0.0
                }

            combined_results[chunk_id]["rrf_score"] += (
                1 / (rrf_k + rank)
            )

            if "similarity" in result:
                combined_results[chunk_id]["similarity"] = (
                    result["similarity"]
                )

            if "score" in result:
                combined_results[chunk_id]["keyword_score"] = (
                    result["score"]
                )

    # Sort by combined RRF score
    ranked_results = sorted(
        combined_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    # Return only the requested number of results
    return ranked_results[:top_k]