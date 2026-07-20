"""测试 health_service.py — Liveness/Readiness/Metrics。"""

import time

import pytest

from app.services.health_service import HealthService


@pytest.fixture
def svc():
    return HealthService()


class TestLiveness:
    """Liveness 存活检查 -- 进程级指标"""
    def test_returns_status_ok(self, svc):
        """返回 status='ok' + app/version/timestamp/uptime_seconds"""
        r = svc.liveness()
        assert r["status"] == "ok"
        assert r["app"] == "KnowBase"
        assert "version" in r
        assert "timestamp" in r
        assert "uptime_seconds" in r
        assert isinstance(r["uptime_seconds"], float)

    def test_uptime_increases(self, svc):
        """uptime 随时间递增"""
        r1 = svc.liveness()
        time.sleep(0.1)
        r2 = svc.liveness()
        assert r2["uptime_seconds"] > r1["uptime_seconds"]


class TestDiskCheck:
    """磁盘空间检查"""
    def test_disk_check_has_status(self, svc):
        """返回 status + free_gb + used_percent + warning/critical flags"""
        r = svc._check_disk()
        assert r["status"] in ("up", "down")
        if r["status"] == "up":
            assert "free_gb" in r
            assert "used_percent" in r
            assert isinstance(r["warning"], bool)
            assert isinstance(r["critical"], bool)


@pytest.mark.asyncio
class TestReadiness:
    """Readiness 就绪检查 -- 所有依赖"""
    async def test_readiness_returns_checks(self, svc):
        """返回 status + checks 字典(含 database/redis/milvus/minio/disk_space)"""
        r = await svc.readiness()
        assert r["status"] in ("healthy", "degraded")
        assert "checks" in r
        for dep in ("database", "redis", "milvus", "minio", "disk_space"):
            assert dep in r["checks"], f"Missing check: {dep}"
            assert r["checks"][dep]["status"] in ("up", "down")

    async def test_degraded_when_deps_down(self, svc):
        """任一项 down 时 status='degraded'"""
        r = await svc.readiness()
        if any(c["status"] == "down" for c in r["checks"].values()):
            assert r["status"] == "degraded"


class TestMetrics:
    """Metrics 监控指标"""
    async def test_metrics_structure(self, svc):
        """返回 system/storage/application/models/connections 五大类指标"""
        r = await svc.metrics()
        for section in ("system", "storage", "application", "models", "connections"):
            assert section in r, f"Missing section: {section}"
