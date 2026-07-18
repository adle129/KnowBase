"""
审计日志中间件。

自动记录每个请求的元信息（操作人、IP 等），
各业务 Service 层显式调用 audit_service 写入具体审计记录。
"""

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class AuditContextMiddleware(BaseHTTPMiddleware):
    """审计上下文中间件。

    为每个请求注入：
    - request_id: 唯一请求 ID（可追溯到日志）
    - operator_id: 当前用户 ID（后续认证模块填充）
    - operator_ip: 客户端 IP
    - start_time: 请求开始时间

    这些信息存入 request.state，供 audit_service 读取。
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # 生成请求 ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # 记录客户端 IP
        client_ip = request.client.host if request.client else "unknown"
        request.state.client_ip = client_ip

        # 记录开始时间
        request.state.start_time = time.time()

        # 默认操作人（认证中间件在模块③中设置）
        request.state.operator_id = None

        response = await call_next(request)

        # 注入请求 ID 到响应头
        response.headers["X-Request-Id"] = request_id

        return response
