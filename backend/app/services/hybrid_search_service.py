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
    print("\n--- TOP RRF CANDIDATES ---")

    for rank, result in enumerate(ranked_results[:10], start=1):
        print({
            "rank": rank,
            "chunk_id": str(result["chunk_id"]),
            "similarity": result["similarity"],
            "keyword_score": result["keyword_score"],
            "rrf_score": round(result["rrf_score"], 6)
        })

    print("--------------------------\n")
    print("\n--- HYBRID SEARCH DEBUG ---")

    for result in ranked_results[:top_k]:
        print({
            "filename": result["filename"],
            "similarity": result["similarity"],
            "keyword_score": result["keyword_score"],
            "rrf_score": round(result["rrf_score"], 6),
        })

    print("---------------------------\n")

    # Filter using semantic similarity or keyword relevance
    relevant_results = [
        result for result in ranked_results
        if (
            result["similarity"] is not None
            and result["similarity"] >= 0.20
        )
        or (
            result["keyword_score"] is not None
            and result["keyword_score"] > 0
        )
    ]

    print("\n--- RAG RELEVANCE CHECK ---")

    print("Total retrieved:", len(ranked_results))
    print("Relevant after filtering:", len(relevant_results))

    for result in ranked_results[:top_k]:
        print({
            "filename": result["filename"],
            "similarity": result["similarity"],
            "keyword_score": result["keyword_score"],
            "accepted": result in relevant_results
        })

    print("---------------------------\n")

    return relevant_results[:top_k]