from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from pydantic import field_validator

class UserCreate(BaseModel):
    email: EmailStr

    username: str = Field(
        min_length=3,
        max_length=100
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if not value.strip():
            raise ValueError("Password cannot contain only whitespace.")

        return value

class UserLogin(BaseModel):
    email: EmailStr

    password: str = Field(
        min_length=8,
        max_length=128
    )

class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    username: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"