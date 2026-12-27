from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.hybrid_search_service import hybrid_search
from app.services.semantic_search_service import semantic_search
import asyncio
from app.services.rag_service import RAGService
from app.services.reranking_service import (
    get_reranking_model,
    rerank_results,
)
from google.genai.errors import ServerError, ClientError
from app.services.llm_service import llm_service
import json
# --------------------------------------------------
# 1. EVALUATION DATASET
# --------------------------------------------------

EVALUATION_DATASET = [

    # --------------------------------
    # SUPPORTED QUESTIONS
    # --------------------------------

    {
        "query": "What technologies does IntelliChat use?",
        "answerable": True,
        "expected_answer": "IntelliChat uses RAG, PostgreSQL, pgvector and Gemini.",
        "relevant_chunks": [
            "0f05fcc1-c4c9-4db7-a6db-21503b9d5fe6",
            "62ac874d-46a1-494c-8f73-f8a9bb651d35"
        ]
    },
    {
        "query": "Where are documents and vector embeddings stored?",
        "answerable": True,
        "expected_answer": "Documents and vector embeddings are stored in PostgreSQL.",
        "relevant_chunks": [
            "0f05fcc1-c4c9-4db7-a6db-21503b9d5fe6"
        ]
    },
    {
        "query": "Which vector extension does IntelliChat use?",
        "answerable": True,
        "expected_answer": "IntelliChat uses pgvector.",
        "relevant_chunks": [
            "62ac874d-46a1-494c-8f73-f8a9bb651d35"
        ]
    },
    {
        "query": "What does Gemini do in IntelliChat?",
        "answerable": True,
        "expected_answer": "Gemini generates responses using retrieved document context.",
        "relevant_chunks": [
            "0f05fcc1-c4c9-4db7-a6db-21503b9d5fe6"
        ]
    },
    {
        "query": "Which embedding model does IntelliChat use?",
        "answerable": True,
        "expected_answer": "IntelliChat uses sentence-transformers/all-MiniLM-L6-v2.",
        "relevant_chunks": [
            "d5b559ef-4b4c-4488-bc70-febd015d114f"
        ]
    },
    {
        "query": "What file formats can IntelliChat process?",
        "answerable": True,
        "expected_answer": "IntelliChat supports PDF, DOCX and TXT files.",
        "relevant_chunks": [
            "00838314-9092-48a2-bb40-e7b12263b8f3"
        ]
    },
    {
        "query": "How many dimensions are in each embedding?",
        "answerable": True,
        "expected_answer": "Each embedding has 384 dimensions.",
        "relevant_chunks": [
            "d5b559ef-4b4c-4488-bc70-febd015d114f"
        ]
    },
    {
        "query": "How does hybrid search combine search results?",
        "answerable": True,
        "expected_answer": "Hybrid search combines semantic and keyword search results using Reciprocal Rank Fusion.",
        "relevant_chunks": [
           "51c80b32-4ac3-4857-a925-9aeec84aa6d8"
        ]
    },
    {
        "query": "How does Gemini generate answers in IntelliChat?",
        "answerable": True,
        "expected_answer": "Gemini generates answers using retrieved document context.",
        "relevant_chunks": [
            "e5f1a87d-f1e4-4102-a883-df445d9bae4b"
        ]
    },
    {
        "query": "How does IntelliChat protect users' documents?",
        "answerable": True,
        "expected_answer": "IntelliChat filters document retrieval using the authenticated user's ID.",
        "relevant_chunks": [
           "b9304fad-bf84-4d89-89e6-2c8bf3ef4c01"
        ]
    },

    # --------------------------------
    # UNSUPPORTED QUESTIONS
    # --------------------------------

    {
        "query": "What is IntelliChat's office address?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    },
    {
        "query": "Who is the CEO of IntelliChat?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    },
    {
        "query": "What is the company's annual revenue?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    },
    {
        "query": "Who founded IntelliChat?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    },
    {
        "query": "When was IntelliChat incorporated?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    },
    {
        "query": "Which programming language is used to build mobile games?",
        "answerable": False,
        "expected_answer": None,
        "relevant_chunks": []
    }
]
EVALUATION_USER_ID = "1e6894ac-8b85-4820-962d-50561b4f1027"

# --------------------------------------------------
# 2. EVALUATION METRICS
# --------------------------------------------------

def calculate_metrics(retrieved_ids, relevant_ids, k=2):

    retrieved_at_k = retrieved_ids[:k]

    relevant_retrieved = [
        chunk_id
        for chunk_id in retrieved_at_k
        if chunk_id in relevant_ids
    ]

    precision = len(relevant_retrieved) / k

    recall = (
        len(relevant_retrieved) / len(relevant_ids)
        if relevant_ids else 0
    )

    reciprocal_rank = 0

    for rank, chunk_id in enumerate(retrieved_at_k, start=1):
        if chunk_id in relevant_ids:
            reciprocal_rank = 1 / rank
            break

    hit_rate = 1 if relevant_retrieved else 0

    return {
        "precision": precision,
        "recall": recall,
        "mrr": reciprocal_rank,
        "hit_rate": hit_rate
    }

# --------------------------------------------------
# 3. RAG ANSWER EVALUATION
# --------------------------------------------------

async def evaluate_rag_answers(db):

    service = RAGService()

    print("\n")
    print("=" * 70)
    print("RAG ANSWER EVALUATION")
    print("=" * 70)

    successful = 0
    failed = 0

    correct = 0
    incorrect = 0

    judge_failed = 0

    for test_case in EVALUATION_DATASET:

        print("\n" + "-" * 70)
        print("Question:", test_case["query"])
        print("Expected answerable:", test_case["answerable"])

        try:
            await asyncio.sleep(5)
            result = await service.generate_rag_response(
                db=db,
                query=test_case["query"],
                user_id=EVALUATION_USER_ID,
                top_k=5
            )

        except (ServerError, ClientError) as error:
            failed += 1

            print("\nGEMINI API ERROR")
            print("Error:", error)
            print("Status: SKIPPED - API request failed")

            continue

        successful += 1

        print("\nExpected answer:")
        print(test_case["expected_answer"])

        print("\nGenerated answer:")
        print(result["answer"])
        if test_case["answerable"]:
            try:
                await asyncio.sleep(5)
                judgement = await evaluate_answer_correctness(
                    question=test_case["query"],
                    expected_answer=test_case["expected_answer"],
                    generated_answer=result["answer"]
                )

                if judgement == "CORRECT":
                    correct += 1
                elif judgement == "INCORRECT":
                    incorrect += 1
                else:
                    judge_failed += 1

                print("\nAnswer correctness:", judgement)

            except (ServerError, ClientError) as error:
                judge_failed += 1
                print("\nJUDGE API ERROR:", error)

        print("\nReturned sources:")

        for source in result["sources"]:
            print(
                f"Filename: {source['filename']} | "
                f"Chunk: {source['chunk_id']}"
            )

        print("\nSource count:", len(result["sources"]))
        print("Model:", result["model"])
        print("Total tokens:", result["total_tokens"])

    print("\n" + "=" * 70)
    print("RAG EVALUATION SUMMARY")
    print("=" * 70)
    print("Successful:", successful)
    print("Failed:", failed)
    print("Total:", successful + failed)

    print("\nANSWER CORRECTNESS")
    print("Correct:", correct)
    print("Incorrect:", incorrect)
    print("Judge failed:", judge_failed)

    judged = correct + incorrect

    if judged > 0:
        accuracy = (correct / judged) * 100
        print(f"Answer Accuracy: {accuracy:.2f}%")
    else:
        print("Answer Accuracy: Not available")
# --------------------------------------------------
# 3. RERANK WITHOUT RELEVANCE FILTERING
# --------------------------------------------------
async def evaluate_answer_correctness(
    question,
    expected_answer,
    generated_answer
):

    evaluation_prompt = f"""
    You are an expert evaluator.

    Evaluate whether the generated answer correctly answers
    the question compared with the expected answer.

    Question:
    {question}

    Expected Answer:
    {expected_answer}

    Generated Answer:
    {generated_answer}

    Rules:
    - Accept correct paraphrasing.
    - Ignore minor wording differences.
    - Reject incorrect or contradictory information.
    - Reject answers that omit important facts.

    Return:
    answer: CORRECT or INCORRECT
    """

    result = await llm_service.generate_response(
        messages=[
            {
                "role": "user",
                "content": evaluation_prompt
            }
        ]
    )

    response = json.loads(result["response"])

    return response["answer"].strip().upper()

def rerank_without_filter(query, results):

    if not results:
        return []

    model = get_reranking_model()

    pairs = [
        (query, result["content"])
        for result in results
    ]

    scores = model.predict(pairs)

    ranked = [
        {
            **result,
            "rerank_score": float(score)
        }
        for result, score in zip(results, scores)
    ]

    return sorted(
        ranked,
        key=lambda item: item["rerank_score"],
        reverse=True
    )


# --------------------------------------------------
# 4. MAIN EVALUATION
# --------------------------------------------------

def main():

    db = SessionLocal()

    try:

        k = 2
        candidate_k = 10

        stages = {
            "Hybrid Search": [],
            "Hybrid + Reranking": [],
            "Hybrid + Reranking + Filtering": []
        }

        # Collect all relevant chunk IDs.

        all_chunk_ids = {
            chunk_id
            for test_case in EVALUATION_DATASET
            for chunk_id in test_case["relevant_chunks"]
        }

        # Find the owner of each evaluation chunk.

        chunk_rows = (
            db.query(
                DocumentChunk.id,
                Document.user_id
            )
            .join(
                Document,
                Document.id == DocumentChunk.document_id
            )
            .filter(
                DocumentChunk.id.in_(all_chunk_ids)
            )
            .all()
        )

        owner_by_chunk = {
            str(chunk_id): str(user_id)
            for chunk_id, user_id in chunk_rows
        }

        missing_chunks = all_chunk_ids - set(owner_by_chunk)

        if missing_chunks:
            raise ValueError(
                f"Evaluation chunks not found: {missing_chunks}"
            )

        print("\nRETRIEVAL BENCHMARK")
        print("=" * 65)



        # Evaluate retrieval only for supported questions.
        for test_case in EVALUATION_DATASET:

            # Unsupported questions have no relevant chunks.
            # They will be evaluated separately for refusal behavior.
            if not test_case["answerable"]:
                continue

            chunks_by_user = {}

            for chunk_id in test_case["relevant_chunks"]:

                user_id = owner_by_chunk[chunk_id]

                chunks_by_user.setdefault(
                    user_id, []
                ).append(chunk_id)

            for user_id, relevant_ids in chunks_by_user.items():

                # Get the same candidate pool for all strategies.

                candidates = hybrid_search(
                    db=db,
                    query_text=test_case["query"],
                    user_id=user_id,
                    top_k=candidate_k
                )
                # Inspect semantic similarity and relevance labels.

                semantic_results = semantic_search(
                    db=db,
                    query_text=test_case["query"],
                    user_id=user_id,
                    top_k=candidate_k
                )

                print("\nSEMANTIC SIMILARITY ANALYSIS")

                for rank, result in enumerate(semantic_results, start=1):

                    is_relevant = (
                        result["chunk_id"] in relevant_ids
                    )

                    print(
                        f"Rank: {rank} | "
                        f"Similarity: {result['similarity']:.4f} | "
                        f"Relevant: {is_relevant} | "
                        f"Chunk: {result['chunk_id']}"
                    )

                # Strategy A: Hybrid Search.

                hybrid_results = candidates

                # Strategy B: Hybrid + Reranking.

                reranked_results = rerank_without_filter(
                    test_case["query"],
                    candidates
                )
                print("\nRERANKING SCORE ANALYSIS")

                for result in reranked_results:
                    is_relevant = result["chunk_id"] in relevant_ids

                    print(
                        f"Score: {result['rerank_score']:.4f} | "
                        f"Relevant: {is_relevant} | "
                        f"Chunk: {result['chunk_id']}"
                    )
                    print("Content:", result["content"][:500])
                    print("-" * 80)

                # Strategy C: Hybrid + Reranking + Filtering.

                filtered_results = rerank_results(
                    query=test_case["query"],
                    results=candidates,
                    top_k=candidate_k
                )

                result_sets = {
                    "Hybrid Search": hybrid_results,
                    "Hybrid + Reranking": reranked_results,
                    "Hybrid + Reranking + Filtering": filtered_results
                }

                print("\n" + "-" * 65)
                print("Query:", test_case["query"])
                print("User:", user_id[:8])

                for stage_name, results in result_sets.items():

                    retrieved_ids = [
                        result["chunk_id"]
                        for result in results
                    ]

                    metrics = calculate_metrics(
                        retrieved_ids,
                        relevant_ids,
                        k
                    )

                    stages[stage_name].append(metrics)

                    print(f"\n{stage_name}")
                    print("Retrieved:", len(results))

                    for result in results[:k]:

                        print(
                            "Chunk:",
                            result["chunk_id"],
                            "Rerank Score:",
                            result.get("rerank_score", "N/A")
                        )

                    print(
                        "Precision@2:",
                        round(metrics["precision"], 4)
                    )

                    print(
                        "Recall@2:",
                        round(metrics["recall"], 4)
                    )

                    print(
                        "MRR:",
                        round(metrics["mrr"], 4)
                    )

                    print(
                        "Hit Rate@2:",
                        metrics["hit_rate"]
                    )

        # --------------------------------------------------
        # 5. FINAL COMPARISON
        # --------------------------------------------------

        print("\n" + "=" * 65)
        print("FINAL COMPARISON")
        print("=" * 65)

        for stage_name, metrics_list in stages.items():

            print(f"\n{stage_name}")

            total = len(metrics_list)

            if total == 0:
                print("No evaluation results.")
                continue

            for metric in (
                "precision",
                "recall",
                "mrr",
                "hit_rate"
            ):

                average = sum(
                    result[metric]
                    for result in metrics_list
                ) / total

                print(
                    f"{metric.upper()}: {average:.4f}"
                )
        # Run actual RAG answer evaluation
        # asyncio.run(evaluate_rag_answers(db))

    finally:
        db.close()


# --------------------------------------------------
# 6. RUN
# --------------------------------------------------

if __name__ == "__main__":
    main()
