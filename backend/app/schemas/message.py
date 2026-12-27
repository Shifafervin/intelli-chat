from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict, field_validator


class MessageCreate(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=10000
    )

    @field_validator("content")
    @classmethod
    def validate_content(cls, value):
        if not value.strip():
            raise ValueError("Message cannot be empty or whitespace")

        return value.strip()


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    token_count: int | None
    metadata_json: dict = Field(default_factory=dict)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
