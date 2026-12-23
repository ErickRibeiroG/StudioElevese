"""Rotas públicas: serviços e horários livres. Rodam contra o Postgres de teste."""

from datetime import datetime, time, timedelta

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Appointment,
    AppointmentStatus,
    CreatedBy,
    Professional,
    SalonSettings,
    Service,
    TimeOff,
    User,
    WorkingHours,
)
from tests.conftest import FIXED_NOW

TZ = FIXED_NOW.tzinfo
MONDAY = "2027-01-04"
TUESDAY = "2027-01-05"


def at(hour: int, minute: int = 0, day: int = 4) -> datetime:
    """Horário de São Paulo em janeiro de 2027 (segunda = dia 4)."""
    return datetime(2027, 1, day, hour, minute, tzinfo=TZ)


def service(name: str, minutes: int, *, order: int = 0, active: bool = True) -> Service:
    return Service(
        name=name, duration_min=minutes, price_cents=3500, display_order=order, active=active
    )


@pytest.fixture
async def salon(session: AsyncSession) -> Professional:
    """Salão configurado: segunda das 9h às 12h, regras padrão (grade de 15 min, 2h, 30 dias)."""
    owner = Professional(name="Dona")
    session.add_all([SalonSettings(id=1), owner])
    await session.flush()
    session.add(
        WorkingHours(professional_id=owner.id, weekday=0, start_time=time(9), end_time=time(12))
    )
    await session.commit()
    return owner


async def add(session: AsyncSession, *objects: object) -> None:
    session.add_all(objects)
    await session.commit()


async def availability(api: httpx.AsyncClient, *services: Service, **params: str) -> httpx.Response:
    return await api.get(
        "/api/availability", params={"service_ids": [str(s.id) for s in services], **params}
    )


async def test_lista_so_servicos_ativos_na_ordem_da_dona(
    session: AsyncSession, api: httpx.AsyncClient
) -> None:
    await add(
        session,
        service("Pedicure", 50, order=2),
        service("Manicure", 45, order=1),
        service("Antigo", 30, order=0, active=False),
    )

    response = await api.get("/api/services")

    assert response.status_code == 200
    body = response.json()
    assert [s["name"] for s in body] == ["Manicure", "Pedicure"]
    assert body[0]["duration_min"] == 45
    assert body[0]["price_cents"] == 3500


async def test_horarios_agrupados_por_dia_no_fuso_do_salao(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure = service("Manicure", 60)
    await add(session, manicure)

    response = await availability(api, manicure, **{"from": MONDAY, "to": TUESDAY})

    assert response.status_code == 200
    body = response.json()
    assert body["timezone"] == "America/Sao_Paulo"
    assert body["duration_min"] == 60
    assert [d["date"] for d in body["days"]] == [MONDAY, TUESDAY]
    monday, tuesday = body["days"]
    assert monday["slots"][0] == "2027-01-04T09:00:00-03:00"
    assert monday["slots"][-1] == "2027-01-04T11:00:00-03:00"
    assert len(monday["slots"]) == 9
    assert tuesday["slots"] == []  # terça não tem atendimento


async def test_varios_servicos_somam_a_duracao(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure, pedicure = service("Manicure", 45), service("Pedicure", 50)
    await add(session, manicure, pedicure)

    response = await availability(api, manicure, pedicure, **{"from": MONDAY, "to": MONDAY})

    body = response.json()
    assert body["duration_min"] == 95
    # 95 min precisam terminar até 12:00: o último início da grade é 10:15.
    assert body["days"][0]["slots"][-1] == "2027-01-04T10:15:00-03:00"


async def test_agendamentos_e_bloqueios_ocupam_a_agenda(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure = service("Manicure", 60)
    client = User(name="Cliente", phone="+5511987654321")
    await add(session, manicure, client)

    def appt(start: datetime, status: AppointmentStatus) -> Appointment:
        return Appointment(
            professional_id=salon.id,
            client_id=client.id,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            status=status.value,
            created_by=CreatedBy.CLIENT.value,
        )

    await add(
        session,
        appt(at(9), AppointmentStatus.CANCELLED),  # cancelado: libera o horário
        appt(at(10), AppointmentStatus.CONFIRMED),
        TimeOff(professional_id=salon.id, starts_at=at(11, 30), ends_at=at(12)),
    )

    response = await availability(api, manicure, **{"from": MONDAY, "to": MONDAY})

    slots = response.json()["days"][0]["slots"]
    assert slots == ["2027-01-04T09:00:00-03:00"]


async def test_sem_datas_vai_de_hoje_ate_o_limite_de_dias(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure = service("Manicure", 60)
    await add(session, manicure)

    response = await availability(api, manicure)

    days = response.json()["days"]
    assert days[0]["date"] == "2027-01-01"  # hoje (FIXED_NOW)
    assert days[-1]["date"] == "2027-01-31"  # hoje + 30 dias
    assert len(days) == 31


async def test_periodo_alem_do_limite_e_cortado(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure = service("Manicure", 60)
    await add(session, manicure)

    response = await availability(api, manicure, **{"from": "2026-12-01", "to": "2027-12-31"})

    days = response.json()["days"]
    assert days[0]["date"] == "2027-01-01"
    assert days[-1]["date"] == "2027-01-31"


async def test_servico_inativo_ou_inexistente(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    antigo = service("Antigo", 30, active=False)
    await add(session, antigo)

    inativo = await availability(api, antigo)
    inexistente = await api.get(
        "/api/availability", params={"service_ids": "00000000-0000-0000-0000-000000000000"}
    )
    sem_servico = await api.get("/api/availability")

    assert inativo.status_code == 422
    assert inexistente.status_code == 422
    assert sem_servico.status_code == 422


async def test_periodo_invertido(
    session: AsyncSession, api: httpx.AsyncClient, salon: Professional
) -> None:
    manicure = service("Manicure", 60)
    await add(session, manicure)

    response = await availability(api, manicure, **{"from": TUESDAY, "to": MONDAY})

    assert response.status_code == 422


async def test_agenda_nao_configurada(session: AsyncSession, api: httpx.AsyncClient) -> None:
    manicure = service("Manicure", 60)
    await add(session, manicure)

    response = await availability(api, manicure)

    assert response.status_code == 503
