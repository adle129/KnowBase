"""测试 /health 端点 — Liveness 存活检查。"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_liveness(async_client: AsyncClient):
    """测试 /health 端点返回存活状态"""
    response = await async_client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "ok"
    assert data["app"] == "KnowBase"
    assert "version" in data
    assert "timestamp" in data
    assert "uptime_seconds" in data
    assert isinstance(data["uptime_seconds"], (int, float))


@pytest.mark.asyncio
async def test_health_openapi_docs(async_client: AsyncClient):
    """测试 OpenAPI 文档可访问"""
    response = await async_client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert data["info"]["title"] == "KnowBase"
    assert data["info"]["version"] == "1.0.0"


@pytest.mark.asyncio
async def test_health_404(async_client: AsyncClient):
    """测试不存在的路由返回 404"""
    response = await async_client.get("/api/v1/nonexistent")
    assert response.status_code == 404
