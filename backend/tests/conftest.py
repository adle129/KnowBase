"""Pytest 全局 fixtures 和配置。"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.dependencies import get_db_session
from app.main import app


@pytest.fixture(autouse=True)
def override_db_dependency():
    """全局覆盖数据库依赖，避免测试连接真实数据库。"""
    mock_session = AsyncMock()
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.delete = MagicMock()

    # 设置 execute → scalars().all() 链，返回空列表
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = []
    mock_session.execute.return_value = mock_result

    async def _fake_get_db():
        yield mock_session

    app.dependency_overrides[get_db_session] = _fake_get_db

    # 测试运行中禁用速率限制（264个test触发120/min限流）
    from app.middleware.rate_limit import RateLimitMiddleware
    _original_dispatch = RateLimitMiddleware.dispatch

    async def _noop_dispatch(self, request, call_next):
        return await call_next(request)

    RateLimitMiddleware.dispatch = _noop_dispatch

    yield mock_session

    app.dependency_overrides.clear()
    RateLimitMiddleware.dispatch = _original_dispatch


@pytest.fixture
async def async_client():
    """创建异步 HTTP 测试客户端。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_db():
    """返回 AsyncMock 数据库会话。"""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    session.delete = MagicMock()
    return session
