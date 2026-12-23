from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    status: Literal["ok"]


@router.get("/health")
async def health() -> HealthOut:
    """Confirma que a API está no ar.

    Não consulta o banco de propósito: o frontend chama esta rota para "acordar" a API,
    e o banco (Neon) precisa poder continuar dormindo quando não há uso.
    """
    return HealthOut(status="ok")
