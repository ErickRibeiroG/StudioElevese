"""Garante que a API só seja usada através do Cloudflare.

Em produção, o navegador fala com o site (Cloudflare Pages), e uma Pages Function
repassa /api/* para o Cloud Run com o header X-Proxy-Secret. Quem tentar acessar o
endereço do Cloud Run diretamente não tem o segredo e recebe 403.
"""

import hmac

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint

PROXY_SECRET_HEADER = "x-proxy-secret"
# IP real da visitante, enviado pela Pages Function (usado no limite de pedidos do login).
CLIENT_IP_HEADER = "x-client-ip"


def require_proxy_secret(app: FastAPI, secret: str) -> None:
    expected = secret.encode()

    @app.middleware("http")
    async def check_proxy_secret(request: Request, call_next: RequestResponseEndpoint) -> Response:
        given = request.headers.get(PROXY_SECRET_HEADER, "").encode()
        # compare_digest: comparação em tempo constante, não revela o segredo aos poucos.
        if not hmac.compare_digest(given, expected):
            return JSONResponse({"detail": "Acesso não permitido."}, status_code=403)
        return await call_next(request)
