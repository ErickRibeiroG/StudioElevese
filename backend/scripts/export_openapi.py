"""Imprime o contrato da API (OpenAPI) em JSON, sem precisar subir o servidor.

Uso (dentro de backend/):
    uv run python -m scripts.export_openapi > openapi.json

O CI usa isto para gerar os tipos do frontend e conferir se estão atualizados.
"""

import json
import sys

from app.core.config import Settings
from app.main import create_app


def main() -> None:
    # Settings explícitas: o contrato não pode depender do .env de quem roda.
    app = create_app(Settings(environment="test"))
    json.dump(app.openapi(), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
