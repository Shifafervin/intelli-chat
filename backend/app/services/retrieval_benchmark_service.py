import json
from pathlib import Path
from sqlalchemy.orm import Session
from app.services.hybrid_search_service import hybrid_search

def calculate_retrieval_metrics(
    retrieved_ids: list[str],
    relevant_ids: list[str],
    k: int = 5
) -> dict:

    if k <= 0:
        raise ValueError("k must be positive.")

    if not relevant_ids:
        raise ValueError("Relevant chunk IDs cannot be empty.")

    retrieved = retrieved_ids[:k]

    relevant_set = set(relevant_ids)

    relevant_retrieved = [
        chunk_id
        for chunk_id in retrieved
        if chunk_id in relevant_set
    ]

    # Precision@K
    precision = len(relevant_retrieved) / k

    # Recall@K
    recall = len(set(relevant_retrieved)) / len(relevant_set)

    # Mean Reciprocal Rank (MRR for one query)
    reciprocal_rank = 0.0

    for rank, chunk_id in enumerate(retrieved, start=1):

        if chunk_id in relevant_set:
            reciprocal_rank = 1 / rank
            break

    # Hit Rate
    hit_rate = 1.0 if relevant_retrieved else 0.0

    return {
        "precision_at_k": precision,
        "recall_at_k": recall,
        "mrr": reciprocal_rank,
        "hit_rate": hit_rate
    }

def run_retrieval_benchmark(
    db: Session,
    user_id: str,
    k: int = 5
) -> dict:

    dataset_path = (
        Path(__file__).resolve().parents[2]
        / "evaluation"
        / "rag_test_dataset.json"
    )

    with open(dataset_path, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not dataset:
        raise ValueError("Evaluation dataset is empty.")

    results = []

    for test_case in dataset:

        question = test_case["question"]
        relevant_ids = test_case["relevant_chunk_ids"]

        # Execute actual hybrid retrieval
        retrieved_chunks = hybrid_search(
            db=db,
            query_text=question,
            user_id=user_id,
            top_k=k
        )

        retrieved_ids = [
            str(chunk["chunk_id"])
            for chunk in retrieved_chunks
        ]

        # Calculate retrieval metrics
        metrics = calculate_retrieval_metrics(
            retrieved_ids=retrieved_ids,
            relevant_ids=relevant_ids,
            k=k
        )

        results.append({
            "question": question,
            "retrieved_chunks": retrieved_ids,
            "relevant_chunks": relevant_ids,
            "metrics": metrics
        })

    # Calculate average metrics across all questions
    total_questions = len(results)

    average_metrics = {
        metric: sum(
            result["metrics"][metric]
            for result in results
        ) / total_questions
        for metric in (
            "precision_at_k",
            "recall_at_k",
            "mrr",
            "hit_rate"
        )
    }

    return {
        "total_questions": total_questions,
        "k": k,
        "results": results,
        "average_metrics": average_metrics
    }