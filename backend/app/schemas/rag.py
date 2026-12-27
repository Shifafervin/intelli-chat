from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class RAGRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)
    conversation_id: UUID | None = None

    @field_validator("query")
    @classmethod
    def validate_query(cls, value):
        if not value.strip():
            raise ValueError("Query cannot be empty.")
        return value.strip()

class RAGSource(BaseModel):
    document_id: UUID
    filename: str
    chunk_id: UUID


class RAGResponse(BaseModel):
    answer: str
    topic: str
    sources: list[RAGSource]
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int