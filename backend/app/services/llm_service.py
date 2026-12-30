from google import genai
from app.core.config import settings
from app.schemas.chat import StructuredAIResponse
from typing import Callable
from datetime import datetime
from zoneinfo import ZoneInfo
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage
)

client = genai.Client(
    api_key=settings.GEMINI_API_KEY
)
langchain_model = ChatGoogleGenerativeAI(
    model=settings.GEMINI_MODEL,
    google_api_key=settings.GEMINI_API_KEY,
    max_output_tokens=settings.MAX_OUTPUT_TOKENS,
)

class LLMService:
    def _build_system_prompt(self, system_prompt: str) -> str:

        current_time = datetime.now(
            ZoneInfo("Asia/Kolkata")
        ).strftime("%Y-%m-%d %H:%M:%S")

        return (
            f"{system_prompt}\n\n"

            "REAL-TIME DATE AND TIME:\n"
            f"{current_time} (Asia/Kolkata)\n\n"

            "IMPORTANT TIME INSTRUCTIONS:\n"
            "- Use the provided timestamp as the actual current time.\n"
            "- Never invent or guess the current time.\n"
            "- The timestamp uses 24-hour HH:MM:SS format.\n"
            "- HH represents hours.\n"
            "- MM represents minutes.\n"
            "- SS represents seconds.\n"
            "- Do not confuse minutes with seconds.\n"
            "- If asked for the current time, provide the exact time.\n"
            "- If asked for 12-hour format, convert it correctly.\n"
        )

    def _build_langchain_messages(
        self,
        messages: list[dict],
        system_prompt: str
    ):
        langchain_messages = [
            SystemMessage(
                content=self._build_system_prompt(system_prompt)
            )
        ]

        for message in messages:

            role = message["role"]
            content = message["content"]

            if role == "user":
                langchain_messages.append(
                    HumanMessage(content=content)
                )

            elif role == "assistant":
                langchain_messages.append(
                    AIMessage(content=content)
                )

        return langchain_messages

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
        effective_system_prompt = (
            self._build_system_prompt(system_prompt)
            + "\nReturn every answer as structured JSON "
            "with two fields: answer and topic."
        )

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
                "response_schema": StructuredAIResponse.model_json_schema(
                    mode="validation"
                ) | {"additionalProperties": None},

                # Sampling parameters
                "temperature": settings.GEMINI_TEMPERATURE,
                "top_p": settings.GEMINI_TOP_P,
                "top_k": settings.GEMINI_TOP_K,
                "seed": settings.GEMINI_SEED,
                "max_output_tokens": settings.MAX_OUTPUT_TOKENS,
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


    async def generate_response_langchain(
        self,
        messages: list[dict],
        system_prompt: str = settings.SYSTEM_PROMPT
    ):
        langchain_messages = self._build_langchain_messages(
            messages,
            system_prompt
            + "\nReturn every answer as structured JSON "
            "with two fields: answer and topic."
        )

        structured_model = langchain_model.with_structured_output(
            StructuredAIResponse,
            method="json_schema",
            include_raw=True
        )

        result = await structured_model.ainvoke(langchain_messages)

        structured_response = result["parsed"]

        if structured_response is None:
            raise ValueError("LangChain could not parse the structured response.")

        usage = result["raw"].usage_metadata or {}

        prompt_tokens = usage.get("input_tokens", 0)
        completion_tokens = usage.get("output_tokens", 0)
        total_tokens = usage.get("total_tokens", 0)

        return {
            "response": structured_response.model_dump_json(),
            "model": settings.GEMINI_MODEL,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens
        }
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

                # Sampling parameters
                "temperature": settings.GEMINI_TEMPERATURE,
                "top_p": settings.GEMINI_TOP_P,
                "top_k": settings.GEMINI_TOP_K,
                "seed": settings.GEMINI_SEED,
                "max_output_tokens": settings.MAX_OUTPUT_TOKENS,
            }
        )

        usage_metadata = None

        try:
            async for chunk in stream:

                if chunk.text:
                    yield chunk.text

                if chunk.usage_metadata:
                    usage_metadata = chunk.usage_metadata

        finally:
            # Close the Gemini stream if iteration stops early
            close_stream = getattr(stream, "aclose", None)

            if close_stream is not None:
                await close_stream()

        # Capture token usage only after successful stream completion
        if usage_metadata and on_usage:

            on_usage({
                "prompt_tokens": usage_metadata.prompt_token_count or 0,
                "completion_tokens": usage_metadata.candidates_token_count or 0,
                "total_tokens": usage_metadata.total_token_count or 0
            })


    async def stream_response_langchain(
        self,
        messages: list[dict],
        system_prompt: str = settings.SYSTEM_PROMPT,
        on_usage=None
    ):
        langchain_messages = self._build_langchain_messages(
            messages,
            system_prompt
        )

        stream = langchain_model.astream(langchain_messages)

        usage_metadata = None

        try:
            async for chunk in stream:

                if isinstance(chunk.content, str):
                    if chunk.content:
                        yield chunk.content

                elif isinstance(chunk.content, list):
                    for block in chunk.content:
                        if isinstance(block, str):
                            yield block

                        elif isinstance(block, dict) and block.get("type") == "text":
                            text_content = block.get("text", "")

                            if text_content:
                                yield text_content

                if chunk.usage_metadata:
                    usage_metadata = chunk.usage_metadata

        finally:
            close_stream = getattr(stream, "aclose", None)

            if close_stream is not None:
                await close_stream()

        if usage_metadata and on_usage:
            on_usage({
                "prompt_tokens": usage_metadata.get("input_tokens", 0),
                "completion_tokens": usage_metadata.get("output_tokens", 0),
                "total_tokens": usage_metadata.get("total_tokens", 0)
            })
llm_service = LLMService()
