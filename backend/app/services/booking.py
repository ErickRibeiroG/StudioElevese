"""Gravação de agendamentos. (As rotas que usam isto chegam no passo 5.)"""

import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Identifica as travas de agenda entre outras travas que o sistema venha a usar.
SCHEDULE_LOCK_NAMESPACE = 1001


async def lock_schedule(session: AsyncSession, professional_id: uuid.UUID) -> None:
    """Faz as marcações da mesma profissional acontecerem uma de cada vez.

    Chamar no início da transação que grava ou altera um agendamento, ANTES de
    reler a agenda para revalidar o horário. A trava é liberada sozinha no
    commit ou rollback.

    Por quê: sem ela, duas marcações simultâneas no mesmo horário podem levar o
    Postgres a um deadlock (o banco derruba uma delas com um erro genérico).
    Com ela, a segunda espera a primeira terminar e recebe o erro claro da
    exclusion constraint: "horário já ocupado".
    """
    await session.execute(
        text("SELECT pg_advisory_xact_lock(:namespace, hashtext(:professional_id))"),
        {"namespace": SCHEDULE_LOCK_NAMESPACE, "professional_id": str(professional_id)},
    )
