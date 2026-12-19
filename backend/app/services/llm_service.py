from google import genai
from app.core.config import settings
from app.schemas.chat import StructuredAIResponse
from typing import Callable
from datetime import datetime
from zoneinfo import ZoneInfo



client = genai.Client(
    api_key=settings.GEMINI_API_KEY
)


class LLMService:
    def _build_system_prompt(self, system_prompt: str) -> str:
        current_time = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d %H:%M:%S")

        return (
            f"{system_prompt}\n\n"
            "CURRENT DATE AND TIME:\n"
            f"{current_time} (Asia/Kolkata)\n\n"
            "Use this timestamp as the authoritative current date "
            "and time. If the user asks for the current time, provide "
            "it in the requested format. Never claim that you do not "
            "have access to a live clock."
        )

    async def count_tokens(
        self,
        messages: list[dict],
        system_prompt: str = settings.SYSTEM_PROMPT
    ) -> int:

        gemini_messages = []

        for message in messages:

            role = message["role"]

            if role == "assistant":
                role = "model"

            if role not in ["user", "model"]:
                continue

            gemini_messages.append({
                "role": role,
                "parts": [{"text": message["content"]}]
            })

        # Count conversation message tokens
        message_result = await client.aio.models.count_tokens(
            model=settings.GEMINI_MODEL,
            contents=gemini_messages
        )

        
        # Include the current timestamp in the system prompt
        effective_system_prompt = self._build_system_prompt(system_prompt)

        system_result = await client.aio.models.count_tokens(
            model=settings.GEMINI_MODEL,
            contents=effective_system_prompt
        )

        total_tokens = (
            (message_result.total_tokens or 0)
            + (system_result.total_tokens or 0)
        )

        return total_tokens

    async def generate_response(
        self,
        messages: list[dict],
        system_prompt: str = settings.SYSTEM_PROMPT
    ):

        gemini_messages = []

        for message in messages:

            role = message["role"]

            if role == "assistant":
                role = "model"

            if role not in ["user", "model"]:
                continue

            gemini_messages.append({
                "role": role,
                "parts": [{"text": message["content"]}]
            })

        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=gemini_messages,
            config={
                    "system_instruction": (
                        self._build_system_prompt(system_prompt)
                        + "\nReturn every answer as structured JSON "
                        "with two fields: answer and topic."
                    ),
               
                "response_mime_type": "application/json",
                "response_schema": StructuredAIResponse,
            }
        )

        usage = response.usage_metadata

        prompt_tokens = usage.prompt_token_count or 0 if usage else 0
        completion_tokens = usage.candidates_token_count or 0 if usage else 0
        total_tokens = usage.total_token_count or 0 if usage else 0

        structured_response = StructuredAIResponse.model_validate_json(
            response.text
        )

        return {
            "response": structured_response.model_dump_json(),
            "model": settings.GEMINI_MODEL,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        }

    async def generate_title(self, user_message: str) -> str:

        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=f"""
            Generate a concise title for a conversation based on this message.

            Instructions:
            - Understand the user's actual intention.
            - Generate a meaningful title of 2 to 5 words.
            - Do not copy the entire user message.
            - Do not use phrases like "Can you", "Please explain", or "I want".
            - Return only the title.
            - Do not include quotation marks.

            User message:
            {user_message}
            """,
            config={
                "max_output_tokens": 30,
            }
        )

        title = response.text.strip().strip('"').strip("'")

        return title[:255]

    # Streaming method
    async def stream_response(
        self,
        messages: list[dict],
        system_prompt: str = settings.SYSTEM_PROMPT,
        on_usage: Callable[[dict], None] | None = None
    ):

        gemini_messages = []

        for message in messages:

            role = message["role"]

            if role == "assistant":
                role = "model"

            if role not in ["user", "model"]:
                continue

            gemini_messages.append({
                "role": role,
                "parts": [{"text": message["content"]}]
            })

        stream = await client.aio.models.generate_content_stream(
            model=settings.GEMINI_MODEL,
            contents=gemini_messages,
            config={
                "system_instruction": self._build_system_prompt(system_prompt),
            }
        )

        usage_metadata = None

        async for chunk in stream:

            if chunk.text:
                yield chunk.text

            if chunk.usage_metadata:
                usage_metadata = chunk.usage_metadata

        # Capture token usage after streaming completes
        if usage_metadata and on_usage:

            on_usage({
                "prompt_tokens": usage_metadata.prompt_token_count or 0,
                "completion_tokens": usage_metadata.candidates_token_count or 0,
                "total_tokens": usage_metadata.total_token_count or 0
            })


llm_service = LLMService()