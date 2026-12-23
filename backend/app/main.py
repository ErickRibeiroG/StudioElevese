from fastapi import APIRouter, FastAPI

from app.core.config import Settings, get_settings
from app.core.proxy import require_proxy_secret
from app.routers import health, public


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="Studio Elevese API",
        version="0.1.0",
        # Tudo fica sob /api: o Cloudflare repassa só esse caminho para a API.
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    if settings.proxy_secret:
        require_proxy_secret(app, settings.proxy_secret)

    api = APIRouter(prefix="/api")
    api.include_router(health.router)
    api.include_router(public.router)
    app.include_router(api)

    return app


app = create_app()
