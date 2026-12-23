from fastapi import APIRouter, FastAPI

from app.routers import health


def create_app() -> FastAPI:
    app = FastAPI(
        title="Studio Elevese API",
        version="0.1.0",
        # Tudo fica sob /api: o Cloudflare repassa só esse caminho para a API.
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )

    api = APIRouter(prefix="/api")
    api.include_router(health.router)
    app.include_router(api)

    return app


app = create_app()
