from ragas.llms import llm_factory
from ragas.metrics.collections import (
    Faithfulness,
    ContextPrecisionWithoutReference,
    AnswerRelevancy,
)
from ragas.embeddings import HuggingFaceEmbeddings

from app.core.config import settings
from app.services.llm_service import client


class RAGEvaluationService:

    def __init__(self):

        self.evaluator_llm = llm_factory(
            model=settings.GEMINI_MODEL,
            provider="google",
            client=client
        )
        self.evaluator_embeddings = HuggingFaceEmbeddings(
            model="sentence-transformers/all-MiniLM-L6-v2"
        )

        self.answer_relevancy_metric = AnswerRelevancy(
            llm=self.evaluator_llm,
            embeddings=self.evaluator_embeddings
        )

        self.faithfulness_metric = Faithfulness(
            llm=self.evaluator_llm
        )

        self.context_precision_metric = ContextPrecisionWithoutReference(
            llm=self.evaluator_llm
        )

    async def evaluate_rag(
        self,
        question: str,
        answer: str,
        contexts: list[str]
    ):

        if not question or not answer or not contexts:
            raise ValueError(
                "Question, answer, and contexts are required."
            )

        faithfulness = await self.faithfulness_metric.ascore(
            user_input=question,
            response=answer,
            retrieved_contexts=contexts
        )

        context_precision = await self.context_precision_metric.ascore(
            user_input=question,
            response=answer,
            retrieved_contexts=contexts
        )
        answer_relevancy = await self.answer_relevancy_metric.ascore(
            user_input=question,
            response=answer
        )

        return {
            "faithfulness": faithfulness.value,
            "context_precision": context_precision.value,
            "answer_relevancy": answer_relevancy.value
        }

rag_evaluation_service = RAGEvaluationService()