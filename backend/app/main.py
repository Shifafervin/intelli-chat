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
from contextlib import asynccontextmanager
from app.core.redis import connect_redis, close_redis
from app.api.documents import router as documents_router
from app.api.search import router as search_router
from app.api.rag import router as rag_router


logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_redis()

    try:
        yield
    finally:
        await close_redis()
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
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
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(rag_router)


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

@app.get("/health/redis")
async def redis_health():

    from app.core.redis import redis_client

    try:
        await redis_client.ping()

        return {
            "redis": "Redis",
            "status": "connected"
        }

    except Exception:
        logger.exception("REDIS HEALTH CHECK FAILED")

        return {
            "redis": "Redis",
            "status": "disconnected",
            "error": "Redis connection failed."
        }
