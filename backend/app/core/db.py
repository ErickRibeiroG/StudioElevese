from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Any

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

# Códigos de erro do Postgres (SQLSTATE).
# Violação da exclusion constraint: dois agendamentos no mesmo horário.
EXCLUSION_VIOLATION = "23P01"
# Deadlock: pode acontecer quando duas marcações conflitantes chegam ao mesmo tempo
# sem a trava de app.services.booking.lock_schedule().
DEADLOCK_DETECTED = "40P01"


def make_engine(database_url: str, *, null_pool: bool = False) -> AsyncEngine:
    kwargs: dict[str, Any] = {}
    if null_pool:
        kwargs["poolclass"] = NullPool
    return create_async_engine(database_url, **kwargs)


@lru_cache
def get_engine() -> AsyncEngine:
    settings = get_settings()
    # Em produção, sempre sem conexões ociosas: o Neon só "dorme" sem conexões abertas.
    null_pool = settings.db_null_pool or settings.environment == "production"
    return make_engine(settings.database_url, null_pool=null_pool)


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Dependência do FastAPI: uma sessão por requisição."""
    async with get_sessionmaker()() as session:
        yield session


def _sqlstate(exc: DBAPIError) -> str | None:
    orig = exc.orig
    state = getattr(orig, "sqlstate", None)
    if state:
        return state
    return getattr(getattr(orig, "__cause__", None), "sqlstate", None)


def is_exclusion_violation(exc: DBAPIError) -> bool:
    """True quando o erro veio da exclusion constraint (horário já ocupado)."""
    return _sqlstate(exc) == EXCLUSION_VIOLATION


def is_booking_conflict(exc: DBAPIError) -> bool:
    """True quando a marcação falhou porque o horário foi ocupado por outra.

    Cobre a exclusion constraint e também o deadlock que o Postgres pode gerar
    quando duas marcações conflitantes chegam exatamente ao mesmo tempo.
    """
    return _sqlstate(exc) in {EXCLUSION_VIOLATION, DEADLOCK_DETECTED}
