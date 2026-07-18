"""
健康检查 API。

提供 Liveness 存活探测端点，供容器编排和负载均衡器使用。
Readiness 和 Metrics 端点在模块⑩（健康检查与运维监控）中完整实现。
"""

import time

from fastapi import APIRouter

from app.config import settings

router = APIRouter(tags=["health"])

# 记录进程启动时间
_START_TIME = time.time()


@router.get("/health")
async def health_liveness():
    """Liveness 存活检查。

    仅确认进程存活，不检查任何外部依赖。响应时间 < 10ms。

    用途: Kubernetes livenessProbe / Docker healthcheck / 负载均衡器心跳。

    Returns:
        应用状态和运行时间
    """
    uptime_seconds = time.time() - _START_TIME
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "uptime_seconds": round(uptime_seconds, 1),
    }
