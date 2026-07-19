"""
模型管理 API。

CRUD + 连通性测试 + 设为默认 + 使用统计。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.connectors.embedding_adapter import EmbeddingAdapter
from app.connectors.llm_adapter import LLMAdapter
from app.connectors.reranker_adapter import RerankerAdapter
from app.dependencies import get_current_admin, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.model_config import (
    ModelCreateRequest,
    ModelResponse,
    ModelUpdateRequest,
    ModelUsageStatsResponse,
    TestConnectionResponse,
)
from app.services.model_service import model_service

router = APIRouter(prefix="/models", tags=["models"])

# 连通性测试调度器
TEST_CONNECTION_MAP = {
    "llm": LLMAdapter.test_connection,
    "embedding": EmbeddingAdapter.test_connection,
    "reranker": RerankerAdapter.test_connection,
    "multimodal": LLMAdapter.test_connection,  # 多模态复用 LLM 检测
}


@router.get("", response_model=APIResponse[PaginatedData[ModelResponse]])
async def list_models(
    category: str | None = Query(default=None, description="类别筛选"),
    is_enabled: bool | None = Query(default=None, description="启用状态筛选"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """模型列表。"""
    models, total = await model_service.list_models(
        db, category=category, is_enabled=is_enabled, page=page, page_size=page_size
    )
    items = [_to_response(m) for m in models]
    return APIResponse.ok(
        PaginatedData(items=items, total=total, page=page, page_size=page_size)
    )


@router.post("", response_model=APIResponse[ModelResponse])
async def create_model(
    req: ModelCreateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """添加模型。"""
    model = await model_service.create(db, req)
    return APIResponse.ok(_to_response(model))


@router.get("/{model_id}", response_model=APIResponse[ModelResponse])
async def get_model(
    model_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """模型详情。"""
    model = await model_service.get_model(db, model_id)
    return APIResponse.ok(_to_response(model))


@router.put("/{model_id}", response_model=APIResponse[ModelResponse])
async def update_model(
    model_id: str,
    req: ModelUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """更新模型配置。"""
    model = await model_service.update_model(db, model_id, req)
    return APIResponse.ok(_to_response(model))


@router.delete("/{model_id}", response_model=APIResponse)
async def delete_model(
    model_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """删除模型。"""
    await model_service.delete_model(db, model_id)
    return APIResponse.ok(message="模型已删除")


@router.post(
    "/{model_id}/test-connection", response_model=APIResponse[TestConnectionResponse]
)
async def test_connection(
    model_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """连通性测试。"""
    model = await model_service.get_model(db, model_id)

    tester = TEST_CONNECTION_MAP.get(model.category)
    if not tester:
        return APIResponse.ok(
            TestConnectionResponse(success=False, message=f"不支持的模型类别: {model.category}")
        )

    success, message, latency = await tester(model)
    return APIResponse.ok(
        TestConnectionResponse(success=success, message=message, latency_ms=latency)
    )


@router.post("/{model_id}/set-default", response_model=APIResponse[ModelResponse])
async def set_default(
    model_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """设为默认模型。"""
    model = await model_service.set_default(db, model_id)
    return APIResponse.ok(_to_response(model))


@router.get(
    "/{model_id}/stats", response_model=APIResponse[list[ModelUsageStatsResponse]]
)
async def get_stats(
    model_id: str,
    days: int = Query(default=30, ge=1, le=365, description="统计天数"),
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """模型使用统计。"""
    stats = await model_service.get_usage_stats(db, model_id, days=days)
    items = [
        ModelUsageStatsResponse(
            date=str(s.date),
            call_count=s.call_count,
            total_tokens=s.total_tokens,
            avg_response_ms=s.avg_response_ms,
            error_count=s.error_count,
        )
        for s in stats
    ]
    return APIResponse.ok(items)


def _to_response(m) -> ModelResponse:
    """ModelConfig ORM → Pydantic Schema。"""
    return ModelResponse(
        id=str(m.id),
        name=m.name,
        category=m.category,
        provider=m.provider,
        api_base_url=m.api_base_url,
        model_name=m.model_name,
        supported_langs=m.supported_langs,
        is_default=m.is_default,
        is_enabled=m.is_enabled,
        config=m.config,
        health_status=m.health_status,
        health_fail_count=m.health_fail_count,
        last_health_check=str(m.last_health_check) if m.last_health_check else None,
        created_at=str(m.created_at) if m.created_at else None,
        updated_at=str(m.updated_at) if m.updated_at else None,
    )
