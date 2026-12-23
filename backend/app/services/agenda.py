"""Busca no banco o que a regra de disponibilidade precisa.

A regra em si (app.services.availability) é pura e não acessa o banco. Este módulo
faz a ponte: lê configurações, horário de atendimento, bloqueios e agendamentos.
Também será usado na hora de gravar um agendamento, para revalidar o horário.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Appointment, AppointmentStatus, Professional, SalonSettings, TimeOff
from app.models import WorkingHours as WorkingHoursRow
from app.services.availability import BookingRules, Interval, WorkingWindow


class AgendaNotConfiguredError(Exception):
    """Faltam as configurações do salão ou a profissional. Rode o seed."""


@dataclass(frozen=True, slots=True)
class Agenda:
    working_hours: list[WorkingWindow]
    appointments: list[Interval]
    blocks: list[Interval]


async def load_salon_settings(session: AsyncSession) -> SalonSettings:
    salon = await session.get(SalonSettings, 1)
    if salon is None:
        raise AgendaNotConfiguredError("Configurações do salão não encontradas.")
    return salon


def booking_rules(salon: SalonSettings) -> BookingRules:
    return BookingRules(
        timezone=ZoneInfo(salon.timezone),
        slot_step=timedelta(minutes=salon.slot_step_min),
        buffer=timedelta(minutes=salon.buffer_min),
        min_advance=timedelta(hours=salon.min_advance_hours),
        max_advance_days=salon.max_advance_days,
    )


async def default_professional(session: AsyncSession) -> Professional:
    """Quem atende. Hoje o salão tem uma só profissional: a primeira ativa."""
    professional = await session.scalar(
        select(Professional).where(Professional.active).order_by(Professional.created_at).limit(1)
    )
    if professional is None:
        raise AgendaNotConfiguredError("Nenhuma profissional ativa cadastrada.")
    return professional


async def load_agenda(
    session: AsyncSession,
    *,
    professional_id: uuid.UUID,
    rules: BookingRules,
    start: datetime,
    end: datetime,
) -> Agenda:
    """Horário semanal, mais o que ocupa a agenda entre `start` e `end` (com fuso)."""
    hours = await session.scalars(
        select(WorkingHoursRow).where(WorkingHoursRow.professional_id == professional_id)
    )

    # Agendamentos um pouco antes ou depois do período também contam, por causa do buffer.
    appointments = await session.execute(
        select(Appointment.starts_at, Appointment.ends_at).where(
            Appointment.professional_id == professional_id,
            Appointment.status != AppointmentStatus.CANCELLED.value,
            Appointment.starts_at < end + rules.buffer,
            Appointment.ends_at > start - rules.buffer,
        )
    )
    blocks = await session.execute(
        select(TimeOff.starts_at, TimeOff.ends_at).where(
            TimeOff.professional_id == professional_id,
            TimeOff.starts_at < end,
            TimeOff.ends_at > start,
        )
    )

    return Agenda(
        working_hours=[WorkingWindow(h.weekday, h.start_time, h.end_time) for h in hours],
        appointments=[Interval(s, e) for s, e in appointments],
        blocks=[Interval(s, e) for s, e in blocks],
    )
