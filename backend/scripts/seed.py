"""Popula o banco com o mínimo para o sistema funcionar.

Uso (dentro de backend/):
    uv run python -m scripts.seed              # configurações, profissional, horários e admin
    uv run python -m scripts.seed --exemplos   # + serviços de exemplo (preços fictícios)

O telefone da dona vem de ADMIN_PHONE (e o nome de ADMIN_NAME) no arquivo .env.
Pode rodar quantas vezes quiser: só cria o que estiver faltando.
"""

import argparse
import asyncio
from datetime import time

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_engine, get_sessionmaker
from app.core.phone import normalize_phone
from app.models import Professional, SalonSettings, Service, User, UserRole, WorkingHours

# Horário inicial (a dona ajusta depois pelo painel): terça a sexta 09–12 e 13–19, sábado 09–15.
DEFAULT_WORKING_HOURS = [
    *[(weekday, time(9), time(12)) for weekday in (1, 2, 3, 4)],
    *[(weekday, time(13), time(19)) for weekday in (1, 2, 3, 4)],
    (5, time(9), time(15)),
]

# Só com --exemplos. Valores fictícios, para testar as telas.
EXAMPLE_SERVICES = [
    ("Manicure", "Cutilagem e esmaltação tradicional.", 45, 3500),
    ("Pedicure", "Cutilagem e esmaltação tradicional dos pés.", 50, 4000),
    ("Mão e pé", "Manicure e pedicure no mesmo atendimento.", 90, 7000),
    ("Esmaltação em gel", "Esmaltação com gel e secagem em cabine.", 90, 11000),
    ("Spa dos pés", "Esfoliação, hidratação e massagem.", 40, 5000),
]


async def seed(session: AsyncSession, *, with_examples: bool) -> list[str]:
    settings = get_settings()
    log: list[str] = []

    if await session.get(SalonSettings, 1) is None:
        session.add(SalonSettings(id=1))
        log.append("Configurações do salão criadas com os valores padrão.")

    professional = await session.scalar(select(Professional).order_by(Professional.created_at))
    if professional is None:
        professional = Professional(name=settings.admin_name)
        session.add(professional)
        await session.flush()
        log.append(f"Profissional criada: {professional.name}.")

    hours_count = await session.scalar(
        select(func.count())
        .select_from(WorkingHours)
        .where(WorkingHours.professional_id == professional.id)
    )
    if not hours_count:
        for weekday, start, end in DEFAULT_WORKING_HOURS:
            session.add(
                WorkingHours(
                    professional_id=professional.id, weekday=weekday, start_time=start, end_time=end
                )
            )
        log.append("Horário de atendimento inicial criado (ajuste depois pelo painel).")

    if settings.admin_phone:
        phone = normalize_phone(settings.admin_phone)
        user = await session.scalar(select(User).where(User.phone == phone))
        if user is None:
            session.add(User(name=settings.admin_name, phone=phone, role=UserRole.ADMIN.value))
            log.append(f"Administradora criada: {settings.admin_name} ({phone}).")
        elif user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN.value
            log.append(f"Usuária {phone} promovida a administradora.")
    else:
        log.append("ATENÇÃO: ADMIN_PHONE não definido no .env; nenhuma administradora criada.")

    if with_examples:
        services_count = await session.scalar(select(func.count()).select_from(Service))
        if not services_count:
            for order, (name, description, duration, price) in enumerate(EXAMPLE_SERVICES):
                session.add(
                    Service(
                        name=name,
                        description=description,
                        duration_min=duration,
                        price_cents=price,
                        display_order=order,
                    )
                )
            log.append(f"{len(EXAMPLE_SERVICES)} serviços de exemplo criados.")

    await session.commit()
    return log


async def main(with_examples: bool) -> None:
    try:
        async with get_sessionmaker()() as session:
            log = await seed(session, with_examples=with_examples)
    finally:
        await get_engine().dispose()
    print("\n".join(log) if log else "Nada a fazer: o banco já estava populado.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--exemplos", action="store_true", help="cria serviços de exemplo")
    args = parser.parse_args()
    asyncio.run(main(with_examples=args.exemplos))
