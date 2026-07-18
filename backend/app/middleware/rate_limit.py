"""
速率限制中间件。

基于滑动窗口算法，使用内存计数限制每个 IP 的请求频率。
在后续模块（Redis 集成）开发时升级为 Redis 分布式计数器。
"""

import time
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.exceptions import RateLimitError


class RateLimitMiddleware(BaseHTTPMiddleware):
    """基于内存的请求速率限制中间件。

    每个 IP 每分钟最多 120 次请求。
    后续升级为 Redis 实现以支持多实例部署。

    Attributes:
        _requests: IP → (时间戳列表) 的映射
        _window: 时间窗口（秒），默认 60
        _max_requests: 窗口内最大请求数，默认 120
    """

    def __init__(self, app, max_requests: int = 120, window: int = 60):
        super().__init__(app)
        self._max_requests = max_requests
        self._window = window
        self._requests: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """拦截请求并检查速率限制。

        Args:
            request: HTTP 请求
            call_next: 下一个中间件

        Returns:
            HTTP 响应

        Raises:
            RateLimitError: 超过限制时抛出
        """
        # 获取客户端 IP
        client_ip = request.client.host if request.client else "unknown"

        # 获取当前时间
        now = time.time()

        # 清理过期记录
        cutoff = now - self._window
        self._requests[client_ip] = [
            t for t in self._requests[client_ip] if t > cutoff
        ]

        # 检查是否超限
        if len(self._requests[client_ip]) >= self._max_requests:
            raise RateLimitError(
                f"请求过于频繁，请稍后再试（每{self._window}秒最多{self._max_requests}次）"
            )

        # 记录本次请求
        self._requests[client_ip].append(now)

        return await call_next(request)
