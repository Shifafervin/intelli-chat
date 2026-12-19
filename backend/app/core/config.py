from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "IntelliChat"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    DATABASE_URL: str = ""
    # OPENAI_API_KEY: str = ""
    # OPENAI_MODEL: str = "gpt-6.2-sol"

    GEMINI_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    TAVILY_MONTHLY_CREDIT_LIMIT: int = 1400
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    SYSTEM_PROMPT: str = "You are IntelliChat, a helpful AI assistant."
    MAX_CONTEXT_TOKENS: int = 8000
    # Gemini API cost configuration
    GEMINI_BILLING_TIER: str = "free"

    GEMINI_INPUT_PRICE_PER_MILLION: float = 0.30
    GEMINI_OUTPUT_PRICE_PER_MILLION: float = 2.50
    # Monthly API spending limit per user (USD)
    MAX_MONTHLY_SPEND_USD: float = 5.0
    SECRET_KEY: str

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ALGORITHM: str = "HS256"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()