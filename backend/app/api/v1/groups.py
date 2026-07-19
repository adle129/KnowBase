"""
用户组管理 API。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.group import AddMemberRequest, GroupCreate, GroupMemberResponse, GroupResponse, GroupUpdate
from app.services import group_service

router = APIRouter(prefix="/groups", tags=["groups"])


@router.get("", response_model=APIResponse[PaginatedData[GroupResponse]])
async def list_groups(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    groups, total = await group_service.list_groups(db, page, page_size)
    items = [GroupResponse(id=str(g.id), name=g.name, description=g.description,
                           created_by=str(g.created_by) if g.created_by else None,
                           created_at=str(g.created_at) if g.created_at else None,
                           updated_at=str(g.updated_at) if g.updated_at else None) for g in groups]
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))


@router.post("", response_model=APIResponse[GroupResponse])
async def create_group(
    req: GroupCreate, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    g = await group_service.create_group(db, req, admin["sub"])
    return APIResponse.ok(GroupResponse(id=str(g.id), name=g.name, description=g.description,
                                        created_by=str(g.created_by) if g.created_by else None))


@router.put("/{group_id}", response_model=APIResponse[GroupResponse])
async def update_group(
    group_id: str, req: GroupUpdate,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    g = await group_service.update_group(db, group_id, req)
    return APIResponse.ok(GroupResponse(id=str(g.id), name=g.name, description=g.description))


@router.delete("/{group_id}", response_model=APIResponse)
async def delete_group(
    group_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    await group_service.delete_group(db, group_id)
    return APIResponse.ok(message="用户组已删除")


@router.post("/{group_id}/members", response_model=APIResponse[GroupMemberResponse])
async def add_member(
    group_id: str, req: AddMemberRequest,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    m = await group_service.add_member(db, group_id, req.user_id)
    return APIResponse.ok(GroupMemberResponse(id=str(m.id), user_id=str(m.user_id), group_id=str(m.group_id),
                                              created_at=str(m.created_at) if m.created_at else None))


@router.delete("/{group_id}/members/{user_id}", response_model=APIResponse)
async def remove_member(
    group_id: str, user_id: str,
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    await group_service.remove_member(db, group_id, user_id)
    return APIResponse.ok(message="成员已移除")


@router.get("/{group_id}/members", response_model=APIResponse[list[GroupMemberResponse]])
async def list_members(
    group_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    members = await group_service.list_members(db, group_id)
    return APIResponse.ok([GroupMemberResponse(id=str(m.id), user_id=str(m.user_id), group_id=str(m.group_id),
                                               created_at=str(m.created_at) if m.created_at else None) for m in members])
