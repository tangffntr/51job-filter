from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from src.services.user_service import decode_access_token

EXCLUDED_PATHS = [
    "/api/auth/login",
    "/api/auth/status",
    "/assets/",
    "/favicon.ico",
]


class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        for excluded in EXCLUDED_PATHS:
            if path.startswith(excluded) or path == excluded:
                request.state.user_id = None
                request.state.user_role = None
                request.state.username = None
                return await call_next(request)

        if path.startswith("/api/") or path.startswith("/auth/"):
            token = None
            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
            if not token:
                token = request.cookies.get("auth_token")

            if not token:
                raise HTTPException(status_code=401, detail="未登录")

            payload = decode_access_token(token)
            if not payload:
                raise HTTPException(status_code=401, detail="登录已过期")

            request.state.user_id = payload.get("sub")
            request.state.user_role = payload.get("role")
            request.state.username = payload.get("username")

            if not request.state.user_id:
                raise HTTPException(status_code=401, detail="无效的认证信息")

        else:
            request.state.user_id = None
            request.state.user_role = None
            request.state.username = None

        return await call_next(request)
