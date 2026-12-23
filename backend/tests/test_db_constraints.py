"""Proteções que vivem no próprio banco. Rodam contra o Postgres de verdade."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.db import is_exclusion_violation
from app.models import Appointment, AppointmentStatus, CreatedBy, Professional, User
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


async def test_duas_clientes_ao_mesmo_tempo_so_uma_consegue(
    session: AsyncSession, sessionmaker: async_sessionmaker[AsyncSession]
) -> None:
    owner, _, client = await create_people(session)

    async def book() -> None:
        async with sessionmaker() as s:
            s.add(appointment(owner, client, START))
            await s.commit()

    results = await asyncio.gather(book(), book(), return_exceptions=True)

    errors = [r for r in results if isinstance(r, BaseException)]
    assert len(errors) == 1, results
    assert isinstance(errors[0], IntegrityError)
    assert is_exclusion_violation(errors[0])
