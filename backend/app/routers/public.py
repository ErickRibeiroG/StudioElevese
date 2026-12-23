"""Rotas públicas: o que qualquer visitante pode ver, sem login."""

import datetime as dt
import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import NowDep, SessionDep
from app.models import Service
from app.schemas.public import AvailabilityDay, AvailabilityOut, ServiceOut
from app.services.agenda import (
    AgendaNotConfiguredError,
    booking_rules,
    default_professional,
    load_agenda,
    load_salon_settings,
)
from app.services.availability import available_slots

router = APIRouter(tags=["public"])

# Limite de dias por consulta, para uma requisição não pedir um ano inteiro de agenda.
MAX_RANGE_DAYS = 62


@router.get("/services")
async def list_services(session: SessionDep) -> list[ServiceOut]:
    """Serviços ativos, na ordem definida pela dona."""
    services = await session.scalars(
        select(Service).where(Service.active).order_by(Service.display_order, Service.name)
    )
    return [ServiceOut.model_validate(service) for service in services]


@router.get(
    "/availability",
    responses={
        422: {"description": "Serviço inexistente/inativo ou período inválido."},
        503: {"description": "Agenda ainda não configurada (falta rodar o seed)."},
    },
)
async def get_availability(
    session: SessionDep,
    now: NowDep,
    service_ids: Annotated[list[uuid.UUID], Query(min_length=1, max_length=10)],
    date_from: Annotated[
        dt.date | None, Query(alias="from", description="Primeiro dia. Padrão: hoje.")
    ] = None,
    date_to: Annotated[
        dt.date | None,
        Query(alias="to", description="Último dia. Padrão: o limite de dias à frente."),
    ] = None,
) -> AvailabilityOut:
    """Horários livres para os serviços escolhidos, agrupados por dia (no fuso do salão)."""
    if date_from and date_to and date_to < date_from:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "O fim do período vem antes do início."
        )

    ids = list(dict.fromkeys(service_ids))  # remove repetidos, mantendo a ordem
    services = (
        await session.scalars(select(Service).where(Service.id.in_(ids), Service.active))
    ).all()
    if len(services) != len(ids):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Serviço não encontrado ou indisponível."
        )

    try:
        salon = await load_salon_settings(session)
        professional = await default_professional(session)
    except AgendaNotConfiguredError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "A agenda ainda não foi configurada."
        ) from exc

    rules = booking_rules(salon)
    tz = rules.timezone
    today = now.astimezone(tz).date()
    last_allowed = today + dt.timedelta(days=rules.max_advance_days)
    first_day = max(date_from or today, today)
    last_day = min(
        date_to or last_allowed, last_allowed, first_day + dt.timedelta(days=MAX_RANGE_DAYS)
    )

    duration_min = sum(service.duration_min for service in services)
    days: dict[dt.date, list[dt.datetime]] = {}
    day = first_day
    while day <= last_day:
        days[day] = []
        day += dt.timedelta(days=1)

    if days:
        agenda = await load_agenda(
            session,
            professional_id=professional.id,
            rules=rules,
            start=dt.datetime.combine(first_day, dt.time.min, tzinfo=tz),
            end=dt.datetime.combine(last_day + dt.timedelta(days=1), dt.time.min, tzinfo=tz),
        )
        slots = available_slots(
            date_from=first_day,
            date_to=last_day,
            duration=dt.timedelta(minutes=duration_min),
            working_hours=agenda.working_hours,
            appointments=agenda.appointments,
            blocks=agenda.blocks,
            rules=rules,
            now=now,
        )
        for slot in slots:
            days[slot.date()].append(slot)

    return AvailabilityOut(
        timezone=salon.timezone,
        duration_min=duration_min,
        days=[AvailabilityDay(date=d, slots=s) for d, s in days.items()],
    )
