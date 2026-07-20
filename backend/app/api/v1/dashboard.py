"""
管理员看板 API。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.dashboard import (
    AuditLogResponse,
    HotQuestionsResponse,
    KbDistributionResponse,
    ModelUsageResponse,
    OverviewResponse,
    QaQualityResponse,
    QaTrendResponse,
)
from app.services.dashboard_service import dashboard_service

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/overview", response_model=APIResponse[OverviewResponse])
async def overview(
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    d = await dashboard_service.get_overview(db)
    return APIResponse.ok(OverviewResponse(**d))


@router.get("/dashboard/qa-trends", response_model=APIResponse[QaTrendResponse])
async def qa_trends(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    items = await dashboard_service.get_qa_trends(db, days)
    return APIResponse.ok(QaTrendResponse(items=items))


@router.get("/dashboard/kb-distribution", response_model=APIResponse[KbDistributionResponse])
async def kb_distribution(
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    items = await dashboard_service.get_kb_distribution(db)
    return APIResponse.ok(KbDistributionResponse(items=items))


@router.get("/dashboard/qa-quality", response_model=APIResponse[QaQualityResponse])
async def qa_quality(
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    d = await dashboard_service.get_qa_quality(db)
    return APIResponse.ok(QaQualityResponse(**d))


@router.get("/dashboard/hot-questions", response_model=APIResponse[HotQuestionsResponse])
async def hot_questions(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    items = await dashboard_service.get_hot_questions(db, limit)
    return APIResponse.ok(HotQuestionsResponse(items=items))


@router.get("/dashboard/model-usage", response_model=APIResponse[ModelUsageResponse])
async def model_usage(
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    items = await dashboard_service.get_model_usage(db)
    return APIResponse.ok(ModelUsageResponse(items=items))
