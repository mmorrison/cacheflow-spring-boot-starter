from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional


class KratosAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # In a real scenario, this would call Ory Kratos /sessions/whoami
        # For now, we use a placeholder header for demonstration
        kratos_id = request.headers.get("X-Kratos-Id")

        # Public endpoints that don't need auth
        if request.url.path in ["/", "/docs", "/openapi.json"]:
            return await call_next(request)

        # Basic placeholder check
        if not kratos_id and not request.url.path.startswith("/scrape"):
            # If not a public endpoint and no kratos_id, we could block it
            # But for now let's just attach it if present
            pass

        request.state.kratos_id = kratos_id

        response = await call_next(request)
        return response


def get_current_kratos_id(request: Request) -> Optional[str]:
    return getattr(request.state, "kratos_id", None)
