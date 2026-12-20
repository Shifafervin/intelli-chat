from fastapi import FastAPI
from sqlalchemy import text
from app.api.users import router as users_router
from app.core.config import settings
from app.database.connection import engine
from app.api.conversations import router as conversations_router
from app.api.messages import router as messages_router
from app.api.chat import router as chat_router
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.core.limiter import limiter
from app.core.security_middleware import SecurityHeadersMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import logging
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1"]
)
app.add_middleware(SecurityHeadersMiddleware)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173",
                   "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(users_router)
app.include_router(conversations_router)
app.include_router(messages_router)
app.include_router(chat_router)


@app.get("/")
async def home():
    return {
        "application": settings.APP_NAME,
        "status": "running"
    }


@app.get("/health/database")
def database_health():

    try:
        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "database": "PostgreSQL",
            "status": "connected"
        }

    except Exception:
        logger.exception("DATABASE HEALTH CHECK FAILED")

        return {
            "database": "PostgreSQL",
            "status": "disconnected",
            "error": "Database connection failed."
        }