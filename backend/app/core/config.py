from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_database_url(url: str) -> str:
    """Aceita a URL no formato que o Neon/Postgres entrega e adapta para o asyncpg.

    - `postgres://` ou `postgresql://` viram `postgresql+asyncpg://`
    - `sslmode=require` vira `ssl=require` (o asyncpg não conhece `sslmode`)
    - `channel_binding` é removido (o asyncpg não aceita esse parâmetro na URL)
    """
    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+asyncpg"

    query = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key == "sslmode":
            query.append(("ssl", value))
        elif key == "channel_binding":
            continue
        else:
            query.append((key, value))

    return urlunsplit((scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+asyncpg://elevese:elevese@localhost:5433/elevese"
    # Em produção (Neon) não mantemos conexões ociosas abertas, para o banco poder "dormir".
    db_null_pool: bool = False

    # Usados pelo seed (scripts/seed.py) para criar o acesso de administradora da dona.
    admin_phone: str | None = None
    admin_name: str = "Dona do estúdio"

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        return normalize_database_url(value)


@lru_cache
def get_settings() -> Settings:
    return Settings()
