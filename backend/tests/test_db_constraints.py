"""Proteções que vivem no próprio banco. Rodam contra o Postgres de verdade."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.db import is_booking_conflict, is_exclusion_violation
from app.models import Appointment, AppointmentStatus, CreatedBy, Professional, User
from app.services.booking import lock_schedule
from tests.conftest import alembic_config

START = datetime(2027, 1, 4, 13, 0, tzinfo=UTC)


async def create_people(session: AsyncSession) -> tuple[Professional, Professional, User]:
    owner = Professional(name="Dona")
    other = Professional(name="Outra profissional")
    client = User(name="Cliente", phone="+5511987654321")
    session.add_all([owner, other, client])
    await session.commit()
    return owner, other, client


def appointment(
    professional: Professional,
    client: User,
    start: datetime,
    minutes: int = 60,
    status: AppointmentStatus = AppointmentStatus.CONFIRMED,
) -> Appointment:
    return Appointment(
        professional_id=professional.id,
        client_id=client.id,
        starts_at=start,
        ends_at=start + timedelta(minutes=minutes),
        status=status.value,
        created_by=CreatedBy.CLIENT.value,
    )


def test_modelos_e_migrations_em_sincronia(migrated_db: str) -> None:
    # Falha se alguém mudar um modelo e esquecer de gerar a migration.
    command.check(alembic_config())


async def test_sobreposicao_e_recusada(session: AsyncSession) -> None:
    owner, _, client = await create_people(session)
    session.add(appointment(owner, client, START))
    await session.commit()

    session.add(appointment(owner, client, START + timedelta(minutes=30)))
    with pytest.raises(IntegrityError) as exc_info:
        await session.commit()
    assert is_exclusion_violation(exc_info.value)


async def test_horarios_colados_sao_permitidos(session: AsyncSession) -> None:
    owner, _, client = await create_people(session)
    session.add(appointment(owner, client, START))
    session.add(appointment(owner, client, START + timedelta(minutes=60)))
    await session.commit()


async def test_agendamento_cancelado_libera_o_horario(session: AsyncSession) -> None:
    owner, _, client = await create_people(session)
    session.add(appointment(owner, client, START, status=AppointmentStatus.CANCELLED))
    session.add(appointment(owner, client, START))
    await session.commit()


async def test_profissionais_diferentes_no_mesmo_horario(session: AsyncSession) -> None:
    owner, other, client = await create_people(session)
    session.add(appointment(owner, client, START))
    session.add(appointment(other, client, START))
    await session.commit()


async def book_twice_at_once(
    sessionmaker: async_sessionmaker[AsyncSession],
    owner: Professional,
    client: User,
    *,
    with_lock: bool,
) -> list[BaseException]:
    """Duas marcações idênticas em paralelo. Retorna os erros que ocorreram."""

    async def book() -> None:
        async with sessionmaker() as s:
            if with_lock:
                await lock_schedule(s, owner.id)
            s.add(appointment(owner, client, START))
            await s.commit()

    results = await asyncio.gather(book(), book(), return_exceptions=True)
    return [r for r in results if isinstance(r, BaseException)]


async def count_appointments(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(Appointment)) or 0


# Repetido várias vezes porque corrida entre conexões depende de sorte no tempo.
@pytest.mark.parametrize("rodada", range(10))
async def test_sem_trava_o_banco_ainda_impede_horario_duplicado(
    session: AsyncSession, sessionmaker: async_sessionmaker[AsyncSession], rodada: int
) -> None:
    owner, _, client = await create_people(session)

    errors = await book_twice_at_once(sessionmaker, owner, client, with_lock=False)

    # Só uma marcação é gravada. O erro da outra pode ser a exclusion constraint
    # ou um deadlock, conforme o tempo exato de cada conexão.
    assert len(errors) == 1, errors
    assert isinstance(errors[0], DBAPIError)
    assert is_booking_conflict(errors[0])
    assert await count_appointments(session) == 1


@pytest.mark.parametrize("rodada", range(10))
async def test_com_trava_a_segunda_recebe_horario_ocupado(
    session: AsyncSession, sessionmaker: async_sessionmaker[AsyncSession], rodada: int
) -> None:
    owner, _, client = await create_people(session)

    errors = await book_twice_at_once(sessionmaker, owner, client, with_lock=True)

    # Com a trava, a segunda espera a primeira e sempre recebe o erro claro.
    assert len(errors) == 1, errors
    assert isinstance(errors[0], IntegrityError)
    assert is_exclusion_violation(errors[0])
    assert await count_appointments(session) == 1
