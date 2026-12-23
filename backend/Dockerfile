# syntax=docker/dockerfile:1
#
# Dois alvos:
#   dev   -> usado pelo docker compose; o código chega por volume e recarrega ao salvar.
#   prod  -> imagem enxuta para o Cloud Run (sem dependências de desenvolvimento).

FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.12.9 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app


FROM base AS dev
# O ambiente virtual fica em /opt/venv, fora da pasta montada,
# para não se misturar com o .venv do Windows.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
EXPOSE 8000
# Aplica as migrations e sobe a API com recarregamento automático.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app --reload-dir scripts"]


FROM base AS prod
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY . .
# O Cloud Run informa a porta pela variável PORT.
# As migrations rodam no deploy (GitHub Actions), não a cada vez que o container sobe.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
