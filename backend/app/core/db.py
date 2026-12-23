from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

# Código de erro do Postgres para violação de exclusion constraint
# (no nosso caso: dois agendamentos no mesmo horário).
EXCLUSION_VIOLATION = "23P01"


def make_engine(database_url: str, *, null_pool: bool = False) -> AsyncEngine:
    kwargs: dict[str, Any] = {}
    if null_pool:
        kwargs["poolclass"] = NullPool
    return create_async_engine(database_url, **kwargs)


@lru_cache
def get_engine() -> AsyncEngine:
    settings = get_settings()
    return make_engine(settings.database_url, null_pool=settings.db_null_pool)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Dependência do FastAPI: uma sessão por requisição."""
    async with get_sessionmaker()() as session:
        yield session


def is_exclusion_violation(exc: IntegrityError) -> bool:
    """True quando o erro veio da exclusion constraint (horário já ocupado)."""
    orig = exc.orig
    if getattr(orig, "sqlstate", None) == EXCLUSION_VIOLATION:
        return True
    cause = getattr(orig, "__cause__", None)
    return getattr(cause, "sqlstate", None) == EXCLUSION_VIOLATION
