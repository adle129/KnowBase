"""测试健康检查 API — Liveness/Readiness/Metrics/Alerts。"""

import pytest
from httpx import AsyncClient

from app.services.auth_service import token_service


def _token():
    return token_service.create_access_token("admin-id", "admin", "super_admin")


def _user():
    return token_service.create_access_token("user-1", "user", "user")


@pytest.mark.asyncio
class TestLivenessAPI:
    """Liveness -- 公开访问, 无需认证"""

    async def test_liveness_returns_ok(self, async_client: AsyncClient):
        """无需Token: status='ok', app='KnowBase', 含version/timestamp/uptime"""
        r = await async_client.get("/api/v1/health")
        assert r.status_code == 200
        d = r.json()
        assert d["status"] == "ok"
        assert d["app"] == "KnowBase"
        assert "version" in d
        assert "timestamp" in d
        assert "uptime_seconds" in d
        assert isinstance(d["uptime_seconds"], (int, float))


@pytest.mark.asyncio
class TestReadinessAPI:
    """Readiness -- 公开"""

    async def test_readiness_returns_checks(self, async_client: AsyncClient):
        """无Token可访问: status='healthy'/'degraded', checks含5个依赖"""
        r = await async_client.get("/api/v1/health/readiness")
        assert r.status_code == 200
        d = r.json()
        assert d["status"] in ("healthy", "degraded")
        assert "database" in d["checks"]
        assert "redis" in d["checks"]


@pytest.mark.asyncio
class TestMetricsAPI:
    """Metrics -- 需管理员认证"""

    async def test_metrics_401(self, async_client: AsyncClient):
        """无Token --> code=4001, data=None"""
        r = await async_client.get("/api/v1/health/metrics")
        d = r.json()
        assert d["code"] == 4001
        assert d["data"] is None

    async def test_metrics_403(self, async_client: AsyncClient):
        """普通用户 --> code=4003, data=None"""
        r = await async_client.get("/api/v1/health/metrics",
                                    headers={"Authorization": f"Bearer {_user()}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_metrics_ok(self, async_client: AsyncClient):
        """管理员: 返回200, body含 system/storage 等指标项"""
        r = await async_client.get("/api/v1/health/metrics",
                                    headers={"Authorization": f"Bearer {_token()}"})
        assert r.status_code == 200
        d = r.json()
        # MetricsResponse 直接返回, 无 code/message 包装
        for section in ("system", "storage", "application", "models", "connections"):
            assert section in d, f"Missing: {section}"


@pytest.mark.asyncio
class TestAlertsAPI:
    """告警 -- 需管理员"""

    async def test_alerts_401(self, async_client: AsyncClient):
        """无Token --> code=4001"""
        r = await async_client.get("/api/v1/health/alerts")
        d = r.json()
        assert d["code"] == 4001
        assert d["data"] is None

    async def test_alerts_ok(self, async_client: AsyncClient):
        """管理员: code=0, message='success', data.items=[]"""
        r = await async_client.get("/api/v1/health/alerts",
                                    headers={"Authorization": f"Bearer {_token()}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert d["data"]["items"] == []
        assert d["data"]["total"] == 0
