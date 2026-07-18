"""Pytest 全局 fixtures 和配置。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db_session
from app.main import app


class AsyncContextManagerMock(AsyncMock):
    """支持 async with 的 Mock 对象。"""

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


@pytest.fixture(autouse=True)
def override_db_dependency():
    """全局覆盖数据库依赖，避免测试连接真实数据库。

    将 get_db_session 替换为返回 AsyncMock session 的生成器。
    """
    mock_session = AsyncMock(spec=AsyncSession)
    mock_session.commit = AsyncMock()
    mock_session.rollback = AsyncMock()
    mock_session.close = AsyncMock()
    mock_session.flush = AsyncMock()
    mock_session.refresh = AsyncMock()
    mock_session.add = MagicMock()
    mock_session.delete = MagicMock()

    async def _fake_get_db():
        yield mock_session

    app.dependency_overrides[get_db_session] = _fake_get_db
    yield mock_session
    app.dependency_overrides.clear()


@pytest.fixture
async def async_client():
    """创建异步 HTTP 测试客户端。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_db():
    """返回 AsyncMock 数据库会话。"""
    session = AsyncMock(spec=AsyncSession)
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.add = MagicMock()
    session.delete = MagicMock()
    return session
