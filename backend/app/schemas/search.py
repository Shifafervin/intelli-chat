from uuid import UUID
from pydantic import BaseModel, Field, field_validator

class SearchRequest(BaseModel):
    query: str = Field(
        min_length=1,
        max_length=2000
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10
    )

    @field_validator("query")
    @classmethod
    def validate_query(cls, value):
        if not value.strip():
            raise ValueError("Search query cannot be empty.")

        return value.strip()


class SearchResult(BaseModel):
    document_id: UUID
    filename: str
    chunk_id: UUID
    content: str
    similarity: float


class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[SearchResult]