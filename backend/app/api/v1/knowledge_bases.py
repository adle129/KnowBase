"""
知识库管理 API。
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_current_user, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.knowledge_base import (
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
    KnowledgeBaseUpdate,
    PermissionGrant,
    PermissionResponse,
)
from app.services.knowledge_base_service import kb_service

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


# ===== KB CRUD =====

@router.get("", response_model=APIResponse[PaginatedData[KnowledgeBaseResponse]])
async def list_kbs(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    keyword: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db_session),
    user: dict = Depends(get_current_user),
):
    """知识库列表。管理员查看全部，普通用户仅看有权访问的。"""
    kbs, total = await kb_service.list_kbs(db, page, page_size, keyword)
    items = [_kb_to_response(k) for k in kbs]
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))


@router.post("", response_model=APIResponse[KnowledgeBaseResponse])
async def create_kb(
    req: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """创建知识库。"""
    kb = await kb_service.create(db, req, admin["sub"])
    return APIResponse.ok(_kb_to_response(kb))


@router.get("/{kb_id}", response_model=APIResponse[KnowledgeBaseResponse])
async def get_kb(kb_id: str, db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user)):
    kb = await kb_service.get_kb(db, kb_id)
    return APIResponse.ok(_kb_to_response(kb))


@router.put("/{kb_id}", response_model=APIResponse[KnowledgeBaseResponse])
async def update_kb(
    kb_id: str, req: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    kb = await kb_service.update_kb(db, kb_id, req)
    return APIResponse.ok(_kb_to_response(kb))


@router.delete("/{kb_id}", response_model=APIResponse)
async def delete_kb(
    kb_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    await kb_service.delete_kb(db, kb_id)
    return APIResponse.ok(message="知识库已删除")


# ===== 权限 =====

@router.get("/{kb_id}/permissions", response_model=APIResponse[dict])
async def get_permissions(
    kb_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    query = await kb_service.get_query_permissions(db, kb_id)
    manage = await kb_service.get_manage_permissions(db, kb_id)
    return APIResponse.ok({"query": [_perm_to_response(p) for p in query], "manage": [_perm_to_response(p) for p in manage]})


@router.post("/{kb_id}/permissions/query", response_model=APIResponse[PermissionResponse])
async def grant_query(
    kb_id: str, req: PermissionGrant,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    p = await kb_service.grant_query_permission(db, kb_id, req.target_type, req.target_id, admin["sub"])
    return APIResponse.ok(_perm_to_response(p))


@router.post("/{kb_id}/permissions/manage", response_model=APIResponse[PermissionResponse])
async def grant_manage(
    kb_id: str, req: PermissionGrant,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    p = await kb_service.grant_manage_permission(db, kb_id, req.target_type, req.target_id, admin["sub"])
    return APIResponse.ok(_perm_to_response(p))


@router.delete("/{kb_id}/permissions/query/{perm_id}", response_model=APIResponse)
async def revoke_query(
    kb_id: str, perm_id: str,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    await kb_service.revoke_query_permission(db, perm_id)
    return APIResponse.ok(message="查询权限已撤销")


@router.delete("/{kb_id}/permissions/manage/{perm_id}", response_model=APIResponse)
async def revoke_manage(
    kb_id: str, perm_id: str,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    await kb_service.revoke_manage_permission(db, perm_id)
    return APIResponse.ok(message="管理权限已撤销")


# ===== 选择器 =====

@router.get("/selectable/list", response_model=APIResponse[list[KnowledgeBaseResponse]])
async def selectable_kbs(
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    """返回当前用户有权查询的知识库列表（对话页KB选择器用）。"""
    ids = await kb_service.get_accessible_kb_ids(db, user["sub"])
    if not ids:
        return APIResponse.ok([])
    from sqlalchemy import select
    from app.models.knowledge_base import KnowledgeBase
    r = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id.in_(ids)))
    rows = r.scalars().all()
    return APIResponse.ok([_kb_to_response(k) for k in rows])


def _kb_to_response(k) -> KnowledgeBaseResponse:
    return KnowledgeBaseResponse(
        id=str(k.id), name=k.name, description=k.description, visibility=k.visibility,
        chunk_config=k.chunk_config, storage_limit_mb=k.storage_limit_mb,
        doc_count=k.doc_count, total_size_bytes=k.total_size_bytes,
        created_by=str(k.created_by) if k.created_by else None,
        created_at=str(k.created_at) if k.created_at else None,
        updated_at=str(k.updated_at) if k.updated_at else None,
    )


def _perm_to_response(p) -> PermissionResponse:
    return PermissionResponse(
        id=str(p.id), kb_id=str(p.kb_id), target_type=p.target_type, target_id=str(p.target_id),
        granted_by=str(p.granted_by) if p.granted_by else None,
        created_at=str(p.created_at) if hasattr(p, "created_at") and p.created_at else None,
    )
