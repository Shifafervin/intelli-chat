import asyncio
from app.services.rag_service import rag_service


async def main():
    conversation_messages = [
        {
            "role": "user",
            "content": "Which embedding model does IntelliChat use?"
        },
        {
            "role": "assistant",
            "content": "It uses all-MiniLM-L6-v2."
        },
        {
            "role": "user",
            "content": "How many dimensions does it generate?"
        }
    ]

    rewritten_query = await rag_service.rewrite_query(
        query="How many dimensions does it generate?",
        conversation_messages=conversation_messages
    )

    print("Original query:")
    print("How many dimensions does it generate?")

    print("\nRewritten query:")
    print(rewritten_query)


if __name__ == "__main__":
    asyncio.run(main())