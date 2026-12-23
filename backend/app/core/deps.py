"""Dependências comuns das rotas (injetadas pelo FastAPI)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session


def get_now() -> datetime:
    """Horário atual (UTC). Os testes trocam por um horário fixo."""
    return datetime.now(UTC)


SessionDep = Annotated[AsyncSession, Depends(get_session)]
NowDep = Annotated[datetime, Depends(get_now)]
