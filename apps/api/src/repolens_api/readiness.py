"""Bounded dependency readiness checks with safe public results."""

import asyncio
from collections.abc import Awaitable
from typing import Literal

from redis.asyncio import Redis
from sqlalchemy import text

from repolens_api.database import engine
from repolens_api.settings import get_settings

ReadinessState = Literal["ok", "unavailable"]


async def _database_ready() -> bool:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return True


async def _redis_ready() -> bool:
    settings = get_settings()
    client = Redis.from_url(settings.redis_url)
    try:
        return bool(await client.ping())
    finally:
        await client.aclose()


async def _bounded(check: Awaitable[bool], timeout: float) -> ReadinessState:
    try:
        result = await asyncio.wait_for(check, timeout=timeout)
    except Exception:
        return "unavailable"
    return "ok" if result is True else "unavailable"


async def check_dependencies() -> tuple[ReadinessState, ReadinessState]:
    """Return fixed database and Redis readiness states."""
    timeout = get_settings().readiness_timeout_seconds
    database, redis = await asyncio.gather(
        _bounded(_database_ready(), timeout),
        _bounded(_redis_ready(), timeout),
    )
    return database, redis
