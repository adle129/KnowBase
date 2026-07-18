"""Pytest 全局 fixtures 和配置。

提供异步测试客户端、数据库 mock 等共用 fixture。
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def async_client() -> AsyncClient:
    """创建异步 HTTP 测试客户端。

    使用 ASGI transport 直接与 FastAPI 应用通信，无需启动真实服务器。

    Returns:
        httpx.AsyncClient 实例
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
