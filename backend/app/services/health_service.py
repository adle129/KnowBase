"""
健康检查服务。

提供三级检查: Liveness / Readiness / Metrics + 容量告警。
"""

import os
import time

from app.config import settings


class HealthService:
    """健康检查服务。"""

    def __init__(self, start_time: float = time.time()):
        self.start_time = start_time

    # ===== Liveness =====

    def liveness(self) -> dict:
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "uptime_seconds": round(time.time() - self.start_time, 1),
        }

    # ===== Readiness =====

    async def readiness(self) -> dict:
        checks = {}
        checks["database"] = await self._check_db()
        checks["redis"] = await self._check_redis()
        checks["milvus"] = await self._check_milvus()
        checks["minio"] = await self._check_minio()
        checks["disk_space"] = self._check_disk()

        degraded = any(c["status"] == "down" for c in checks.values())
        return {
            "status": "degraded" if degraded else "healthy",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "checks": checks,
        }

    async def _check_db(self) -> dict:
        try:
            from sqlalchemy import text
            from app.database import engine
            import asyncio
            async with engine.connect() as conn:
                start = time.time()
                await conn.execute(text("SELECT 1"))
                await conn.commit()
                return {"status": "up", "latency_ms": round((time.time() - start) * 1000, 1)}
        except Exception as e:
            return {"status": "down", "error": str(e)[:200]}

    async def _check_redis(self) -> dict:
        try:
            import redis.asyncio as aioredis
            r = aioredis.from_url(settings.REDIS_URL)
            start = time.time()
            await r.ping()
            await r.aclose()
            return {"status": "up", "latency_ms": round((time.time() - start) * 1000, 1)}
        except Exception as e:
            return {"status": "down", "error": str(e)[:200]}

    async def _check_milvus(self) -> dict:
        try:
            from pymilvus import connections
            connections.connect(alias="health", host=settings.MILVUS_HOST,
                                port=settings.MILVUS_PORT, timeout=3)
            return {"status": "up"}
        except Exception as e:
            return {"status": "down", "error": str(e)[:200]}

    async def _check_minio(self) -> dict:
        try:
            from minio import Minio
            client = Minio(settings.MINIO_ENDPOINT,
                           access_key=settings.MINIO_ACCESS_KEY,
                           secret_key=settings.MINIO_SECRET_KEY,
                           secure=settings.MINIO_SECURE)
            client.bucket_exists(settings.MINIO_BUCKET)
            return {"status": "up"}
        except Exception as e:
            return {"status": "down", "error": str(e)[:200]}

    def _check_disk(self) -> dict:
        try:
            stat = os.statvfs(settings.MINIO_BUCKET if "/" in settings.MINIO_BUCKET else ".")
            free = stat.f_frsize * stat.f_bavail // (1024 * 1024 * 1024)
            total = stat.f_frsize * stat.f_blocks // (1024 * 1024 * 1024)
            used_pct = round((1 - stat.f_bavail / stat.f_blocks) * 100, 1) if stat.f_blocks else 0
            return {
                "status": "up", "free_gb": free, "used_percent": used_pct,
                "warning": used_pct > settings.CAPACITY_ALERT_DISK_WARNING_PERCENT,
                "critical": used_pct > settings.CAPACITY_ALERT_DISK_CRITICAL_PERCENT,
            }
        except Exception as e:
            return {"status": "down", "error": str(e)[:200]}

    # ===== Metrics =====

    async def metrics(self) -> dict:
        return {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "uptime_seconds": round(time.time() - self.start_time, 1),
            "system": await self._system_metrics(),
            "storage": self._storage_metrics(),
            "application": {"active_users": 0, "total_documents": 0, "pending_documents": 0},
            "models": {"healthy": 0, "unhealthy": 0, "details": []},
            "connections": {"db_pool_size": settings.DB_POOL_SIZE, "db_pool_used": 0},
        }

    async def _system_metrics(self) -> dict:
        try:
            import psutil
            mem = psutil.virtual_memory()
            return {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_used_mb": mem.used // (1024 * 1024),
                "memory_total_mb": mem.total // (1024 * 1024),
                "memory_percent": mem.percent,
            }
        except Exception:
            return {"cpu_percent": 0, "memory_used_mb": 0, "memory_total_mb": 0, "memory_percent": 0}

    def _storage_metrics(self) -> dict:
        return {"data_disk_free_gb": 0, "data_disk_used_percent": 0}

    # ===== Alerts =====

    async def list_alerts(self, page: int = 1, page_size: int = 20) -> tuple[list, int]:
        """列出告警（从DB读取，当前返回占位）。"""
        return [], 0


health_service = HealthService()
