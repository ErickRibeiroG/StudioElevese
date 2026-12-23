"""Proteções de produção: configuração obrigatória e acesso só pelo Cloudflare."""

import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app

NEON_URL = "postgresql://u:p@ep-x.sa-east-1.aws.neon.tech/neondb?sslmode=require"
SECRET = "s" * 40


def production(**overrides: str) -> Settings:
    values = {"environment": "production", "database_url": NEON_URL, "proxy_secret": SECRET}
    return Settings(**{**values, **overrides})


def test_producao_exige_proxy_secret() -> None:
    with pytest.raises(ValidationError, match="PROXY_SECRET"):
        production(proxy_secret="")
    with pytest.raises(ValidationError, match="PROXY_SECRET"):
        production(proxy_secret="curto")


def test_producao_exige_banco_de_verdade() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        production(database_url="postgresql://elevese:elevese@localhost:5433/elevese")


def test_producao_configurada_corretamente() -> None:
    assert production().proxy_secret == SECRET


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        ({}, 403),
        ({"X-Proxy-Secret": "errado"}, 403),
        ({"X-Proxy-Secret": SECRET}, 200),
    ],
)
async def test_api_so_responde_com_o_segredo_do_proxy(
    headers: dict[str, str], expected: int
) -> None:
    transport = httpx.ASGITransport(app=create_app(production()))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health", headers=headers)

    assert response.status_code == expected
