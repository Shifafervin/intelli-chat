from sentence_transformers import CrossEncoder

_model = None

# Initial experimental threshold.
MIN_RERANK_SCORE = 0.0


def get_reranking_model():
    global _model

    if _model is None:
        _model = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

    return _model


def rerank_results(
    query: str,
    results: list[dict],
    top_k: int = 5
) -> list[dict]:

    if not results:
        return []

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    model = get_reranking_model()

    pairs = [
        (query, result["content"])
        for result in results
    ]

    scores = model.predict(pairs)

    reranked_results = []

    for result, score in zip(results, scores):
        reranked_results.append({
            **result,
            "rerank_score": float(score)
        })

    # Sort by relevance score.
    reranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    # Remove chunks below the relevance threshold.
    relevant_results = [
        result
        for result in reranked_results
        if result["rerank_score"] >= MIN_RERANK_SCORE
    ]

    return relevant_results[:top_k]