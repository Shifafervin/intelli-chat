import asyncio
import redis.asyncio as redis
from app.core.config import settings


async def test_connection():
    client = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True
    )

    try:
        response = await client.ping()
        print("Redis connection successful:", response)
    except Exception as error:
        print("Redis connection failed:", type(error).__name__)
    finally:
        await client.aclose()


asyncio.run(test_connection())