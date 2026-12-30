import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)
import argparse
import json
from app.database.connection import SessionLocal
from app.services.retrieval_benchmark_service import (
    run_retrieval_benchmark
)

def main():

    parser = argparse.ArgumentParser(
        description="Run IntelliChat retrieval benchmark"
    )

    parser.add_argument(
        "--user-id",
        required=True,
        help="UUID of the user who uploaded the evaluation PDF"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5
    )

    args = parser.parse_args()

    if args.top_k <= 0:
        parser.error("--top-k must be positive")

    db = SessionLocal()

    try:

        results = run_retrieval_benchmark(
            db=db,
            user_id=args.user_id,
            k=args.top_k
        )

        print("\n========== RETRIEVAL BENCHMARK RESULTS ==========")

        print(json.dumps(results, indent=4))

        print("\n========== AVERAGE METRICS ==========")

        for metric, score in results["average_metrics"].items():
            print(f"{metric}: {score:.4f}")

    finally:
        db.close()


if __name__ == "__main__":
    main()