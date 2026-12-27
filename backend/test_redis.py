import asyncio
from redis.asyncio import Redis
from app.core.config import settings


async def test_redis():
    client = Redis.from_url(
    settings.REDIS_URL,
    protocol=2,
    socket_connect_timeout=5,
    socket_timeout=5,
    decode_responses=True
)

    try:
        result = await client.ping()
        print("Redis connection successful:", result)

    except Exception as error:
        print("Redis test failed:", type(error).__name__)
        print("Error:", str(error))

    finally:
        await client.aclose()


asyncio.run(test_redis())