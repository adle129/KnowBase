"""
JWT 认证中间件。

从 Authorization Header 中解析 Bearer Token，
验证后将用户信息注入 request.state。
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.services.auth_service import token_service


class JWTAuthMiddleware(BaseHTTPMiddleware):
    """JWT 认证中间件。

    解析 Authorization: Bearer <token>，验证 Token 有效性，
    将用户信息注入 request.state.current_user。

    对于不需要认证的公开端点（如 /health, /auth/login），
    解析失败时不阻断，由各 API 端点自行决定是否要求认证。
    """

    # 不需要认证的公开路径
    PUBLIC_PATHS = {
        "/api/v1/health",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/openapi.json",
        "/docs",
        "/redoc",
    }

    async def dispatch(self, request: Request, call_next) -> Response:
        # 初始化
        request.state.current_user = None

        # 公开路径跳过认证
        if request.url.path in self.PUBLIC_PATHS or request.url.path.startswith(
            "/api/v1/health"
        ):
            return await call_next(request)

        # 解析 Authorization Header
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return await call_next(request)

        token = auth_header[7:]  # 去掉 "Bearer " 前缀

        try:
            payload = token_service.decode_token(token)
            if payload.get("type") == "access":
                request.state.current_user = {
                    "sub": payload.get("sub"),
                    "username": payload.get("username"),
                    "role": payload.get("role"),
                }
        except Exception:
            # Token 无效，不阻断请求，交由 API 端点决定
            pass

        return await call_next(request)
