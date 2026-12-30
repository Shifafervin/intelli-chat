import json
import re
from sqlalchemy.orm import Session
from app.core.config import settings
from app.services.hybrid_search_service import hybrid_search
from app.services.llm_service import llm_service
from uuid import UUID
from app.services.context_service import context_service

class RAGService:

    async def rewrite_query(
        self,
        query: str,
        conversation_messages: list[dict]
    ) -> str:

        if not conversation_messages:
            return query

        history = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in conversation_messages[:-1]
        )

        # No previous conversation means no rewriting is needed.
        if not history.strip():
            return query

        messages = [
            {
                "role": "user",
                "content": f"""
    Rewrite the latest question into a standalone search query.

    Use the conversation history to understand references
    such as "it", "that", or "they".

    Do not answer the question.
    Do not add information that is not present.
    Preserve the original meaning.

    Conversation history:
    {history}

    Latest question:
    {query}

    Return only the rewritten search query.
    """
            }
        ]

        result = await llm_service.generate_response(
            messages=messages,
            system_prompt="You rewrite questions for document retrieval."
        )

        response = json.loads(result["response"])
        rewritten_query = response.get("answer", "").strip()

        return rewritten_query or query

    async def retrieve_document_context(
        self,
        db: Session,
        query: str,
        user_id: str,
        conversation_id: UUID | None = None,
        top_k: int = 5
    ):
        # Retrieve conversation history
        conversation_messages = []

        if conversation_id is not None:
            conversation_messages = await context_service.get_conversation_context(
                db=db,
                conversation_id=conversation_id,
                additional_message={
                    "role": "user",
                    "content": query
                }
            )

        # Rewrite query using conversation history
        search_query = await self.rewrite_query(
            query=query,
            conversation_messages=conversation_messages
        )

        # Retrieve relevant document chunks
        retrieved_chunks = hybrid_search(
            db=db,
            query_text=search_query,
            user_id=user_id,
            top_k=top_k
        )

        if not retrieved_chunks:
            return {
                "context": "",
                "contexts": [],
                "sources": []
            }

        # Build document context
        selected_chunks = retrieved_chunks.copy()

        while selected_chunks:
            context_parts = []

            for index, chunk in enumerate(selected_chunks, start=1):
                context_parts.append(
                    f"""
    [Source {index}]
    Filename: {chunk['filename']}
    Content: {chunk['content']}
    """
                )

            document_context = "\n".join(context_parts)

            system_prompt = f"""
    Use the following uploaded document context to answer the question.

    DOCUMENT CONTEXT:
    {document_context}
    """

            input_tokens = await llm_service.count_tokens(
                messages=[
                    {
                        "role": "user",
                        "content": query
                    }
                ],
                system_prompt=system_prompt
            )

            if input_tokens <= settings.MAX_CONTEXT_TOKENS:
                break

            selected_chunks.pop()

        if not selected_chunks:
            return {
                "context": "",
                "contexts": [],
                "sources": []
            }

        # Prepare source metadata
        sources = [
            {
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "chunk_id": chunk["chunk_id"]
            }
            for chunk in selected_chunks
        ]

        return {
            "context": document_context,
            "contexts": [
                chunk["content"] for chunk in selected_chunks
            ],
            "sources": sources
        }
    
    async def generate_rag_response(
        self,
        db: Session,
        query: str,
        user_id: str,
        top_k: int = 5,
        conversation_id: UUID | None = None
    ):
        # Retrieve conversation history when conversation_id is provided
        conversation_messages = []

        if conversation_id is not None:
            conversation_messages = await context_service.get_conversation_context(
                db=db,
                conversation_id=conversation_id,
                additional_message={
                    "role": "user",
                    "content": query
                }
            )


        # 1. Rewrite the query using conversation history
        search_query = await self.rewrite_query(
            query=query,
            conversation_messages=conversation_messages
        )

        # Retrieve relevant chunks using hybrid search
        retrieved_chunks = hybrid_search(
            db=db,
            query_text=search_query,
            user_id=user_id,
            top_k=top_k
        )

        # # Remove duplicate chunks
        # unique_chunks = []
        # seen_chunks = set()

        # for chunk in retrieved_chunks:
        #     chunk_id = chunk["chunk_id"]

        #     if chunk_id not in seen_chunks:
        #         unique_chunks.append(chunk)
        #         seen_chunks.add(chunk_id)

        # retrieved_chunks = unique_chunks

        if not retrieved_chunks:
            return {
                "answer": (
                    "I couldn't find relevant information "
                    "in your uploaded documents."
                ),
                "topic": "Document Search",
                "sources": [],
                "model": "Not used",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0
            }

        # 2. Build context within the token budget
        messages = [
            {
                "role": "user",
                "content": query
            }
        ]

        selected_chunks = retrieved_chunks.copy()

        while selected_chunks:

            context_parts = []

            for index, chunk in enumerate(selected_chunks, start=1):
                context_parts.append(
                    f"""
        [Source {index}]
        Filename: {chunk['filename']}
        Content: {chunk['content']}
        """
                )

            document_context = "\n".join(context_parts)

            system_prompt = f"""
        You are an AI assistant that answers questions
        using the provided document context.

        RULES:
        1. Answer using only the supplied document context.
        2. Do not invent facts or information.
        3. If the answer is unavailable, clearly say so.
        4. Cite supporting sources using labels such as [Source 1].
        5. Place citations immediately after supporting claims.
        6. Use only the source labels provided.
        7. Do not create fake source references.
        8. Keep the answer clear and relevant.

        DOCUMENT CONTEXT:

        {document_context}
        """

            input_tokens = await llm_service.count_tokens(
                messages=messages,
                system_prompt=system_prompt
            )

            if input_tokens <= settings.MAX_CONTEXT_TOKENS:
                break

            # Remove the lowest-ranked chunk
            selected_chunks.pop()

        retrieved_chunks = selected_chunks
        if not retrieved_chunks:
            return {
                "answer": (
                    "The retrieved document context exceeds the available "
                    "token budget. Please try a shorter or more specific question."
                ),
                "topic": "Document Search",
                "sources": [],
                "model": "Not used",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0
            }

        # 4. Send question and context to Gemini
        messages = [
            {
                "role": "user",
                "content": query
            }
        ]

        llm_result = await llm_service.generate_response(
            messages=messages,
            system_prompt=system_prompt
        )

        # 5. Parse structured Gemini response
        ai_response = json.loads(llm_result["response"])

        # 6. Extract cited source numbers from Gemini's answer
        cited_source_numbers = set()

        citation_groups = re.findall(
            r"\[Sources?\s+([^\]]+)\]",
            ai_response["answer"],
            flags=re.IGNORECASE
        )

        for citation_group in citation_groups:
            numbers = re.findall(
                r"(?:Source\s*)?(\d+)",
                citation_group,
                flags=re.IGNORECASE
            )

            cited_source_numbers.update(int(number) for number in numbers)
        # Return only sources cited in the answer
        sources = [
            {
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "chunk_id": chunk["chunk_id"]
            }
            for index, chunk in enumerate(retrieved_chunks, start=1)
            if index in cited_source_numbers
        ]
        # 7. Return answer, sources and token usage
        return {
            "answer": ai_response["answer"],
            "topic": ai_response["topic"],
            "sources": sources,
            "model": llm_result["model"],
            "prompt_tokens": llm_result["prompt_tokens"],
            "completion_tokens": llm_result["completion_tokens"],
            "total_tokens": llm_result["total_tokens"]
        }


rag_service = RAGService()
