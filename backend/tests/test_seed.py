from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import Professional, SalonSettings, Service, User, UserRole, WorkingHours
from scripts.seed import seed


async def count(session: AsyncSession, model: type) -> int:
    return await session.scalar(select(func.count()).select_from(model)) or 0


async def test_seed_cria_o_basico_e_pode_rodar_de_novo(session: AsyncSession, monkeypatch) -> None:
    monkeypatch.setenv("ADMIN_PHONE", "(11) 98765-4321")
    monkeypatch.setenv("ADMIN_NAME", "Dona Teste")
    get_settings.cache_clear()
    try:
        await seed(session, with_examples=True)
        second_run = await seed(session, with_examples=True)
    finally:
        get_settings.cache_clear()

    assert second_run == []  # nada novo na segunda execução
    assert await count(session, SalonSettings) == 1
    assert await count(session, Professional) == 1
    assert await count(session, WorkingHours) == 9
    assert await count(session, Service) == 5

    admin = await session.scalar(select(User))
    assert admin is not None
    assert admin.phone == "+5511987654321"
    assert admin.role == UserRole.ADMIN
