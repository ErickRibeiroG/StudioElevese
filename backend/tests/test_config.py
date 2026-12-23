import pytest

from app.core.config import normalize_database_url
from app.core.phone import InvalidPhoneError, normalize_phone


def test_url_do_neon_vira_asyncpg() -> None:
    url = (
        "postgresql://user:pass@ep-x-pooler.sa-east-1.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    assert normalize_database_url(url) == (
        "postgresql+asyncpg://user:pass@ep-x-pooler.sa-east-1.aws.neon.tech/neondb?ssl=require"
    )


def test_url_postgres_curta() -> None:
    assert normalize_database_url("postgres://u:p@localhost:5433/db") == (
        "postgresql+asyncpg://u:p@localhost:5433/db"
    )


def test_url_ja_no_formato_certo_nao_muda() -> None:
    url = "postgresql+asyncpg://u:p@localhost:5433/db"
    assert normalize_database_url(url) == url


@pytest.mark.parametrize(
    "raw",
    ["(11) 98765-4321", "11987654321", "+55 11 98765-4321", "+5511987654321"],
)
def test_telefone_normalizado_para_e164(raw: str) -> None:
    assert normalize_phone(raw) == "+5511987654321"


@pytest.mark.parametrize("raw", ["", "123", "abc", "(11) 1234"])
def test_telefone_invalido(raw: str) -> None:
    with pytest.raises(InvalidPhoneError):
        normalize_phone(raw)
