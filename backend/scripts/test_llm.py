import asyncio

from app.services.llm_service import llm_service


async def test_llm():

    messages = [
        {
            "role": "user",
            "content": "My name is Alex."
        },
        {
            "role": "assistant",
            "content": "Hello Alex! Nice to meet you."
        },
        {
            "role": "user",
            "content": "What is my name?"
        }
    ]

    print("Sending conversation history to Gemini...")

    try:
        result = await llm_service.generate_response(
            messages=messages
        )

        print("\nGemini Response:")
        print(result["response"])

        print("\nToken Usage:")
        print("Model:", result["model"])
        print("Input tokens:", result["prompt_tokens"])
        print("Output tokens:", result["completion_tokens"])
        print("Total tokens:", result["total_tokens"])

    except Exception as error:
        print("\nGemini request failed.")
        print("Error type:", type(error).__name__)
        print("Error:", error)


if __name__ == "__main__":
    asyncio.run(test_llm())