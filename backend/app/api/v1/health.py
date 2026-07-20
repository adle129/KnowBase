"""
健康检查 API — Liveness / Readiness / Metrics / Alerts。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.health import AlertItem, MetricsResponse, ReadinessResponse
from app.services.health_service import health_service

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_liveness():
    """Liveness 存活检查 — 仅确认进程存活，不检查外部依赖。"""
    return health_service.liveness()


@router.get("/health/readiness", response_model=ReadinessResponse)
async def health_readiness():
    """Readiness 就绪检查 — 检查 Postgres/Redis/Milvus/MinIO/Disk。"""
    return await health_service.readiness()


@router.get("/health/metrics", response_model=MetricsResponse)
async def health_metrics(
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """Metrics 监控指标 — 需管理员认证。"""
    return await health_service.metrics()


@router.get("/health/alerts", response_model=APIResponse[PaginatedData[AlertItem]])
async def list_alerts(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """告警列表 — 需管理员认证。"""
    items, total = await health_service.list_alerts(page, page_size)
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))
