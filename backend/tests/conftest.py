"""Fixtures compartilhadas.

Os testes que usam banco precisam do Postgres local (`docker compose up -d` na raiz).
Sem ele, esses testes são pulados localmente, mas FALHAM no CI (variável CI definida),
para nunca passarem em silêncio.
"""

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings, normalize_database_url
from app.core.db import get_session, make_engine
from app.core.deps import get_now
from app.main import create_app
from app.models import Base

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_DATABASE_URL = normalize_database_url(
    os.environ.get(
        "TEST_DATABASE_URL", "postgresql+asyncpg://elevese:elevese@localhost:5433/elevese_test"
    )
)


def alembic_config() -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    # O configparser trata "%" como especial.
    cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL.replace("%", "%%"))
    return cfg


async def _reset_schema() -> None:
    engine = make_engine(TEST_DATABASE_URL, null_pool=True)
    try:
        async with engine.begin() as conn:
            await conn.execute(text("DROP SCHEMA public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
    finally:
        await engine.dispose()


@pytest.fixture(scope="session")
def migrated_db() -> str:
    """Banco de teste limpo e com todas as migrations aplicadas (uma vez por sessão)."""
    try:
        asyncio.run(_reset_schema())
    except OSError as exc:
        if os.environ.get("CI"):
            raise
        pytest.skip(f"Postgres de teste indisponível ({exc}). Rode: docker compose up -d")
    command.upgrade(alembic_config(), "head")
    return TEST_DATABASE_URL


@pytest.fixture
async def engine(migrated_db: str) -> AsyncIterator[AsyncEngine]:
    eng = make_engine(migrated_db, null_pool=True)
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    async with eng.begin() as conn:
        await conn.execute(text(f"TRUNCATE {tables} CASCADE"))
    yield eng
    await eng.dispose()


@pytest.fixture
def sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def session(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as s:
        yield s


# "Agora" fixo nos testes da API: sexta-feira, 01/01/2027, 08:00 em São Paulo.
FIXED_NOW = datetime(2027, 1, 1, 8, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


@pytest.fixture
async def api(
    sessionmaker: async_sessionmaker[AsyncSession],
) -> AsyncIterator[httpx.AsyncClient]:
    """Cliente HTTP da API usando o banco de teste e o horário FIXED_NOW."""
    app = create_app(Settings(environment="test"))

    async def test_session() -> AsyncIterator[AsyncSession]:
        async with sessionmaker() as s:
            yield s

    app.dependency_overrides[get_session] = test_session
    app.dependency_overrides[get_now] = lambda: FIXED_NOW
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
