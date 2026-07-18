"""
用户管理 API。

用户 CRUD + 密码重置 — 仅管理员可调用。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.user import (
    PasswordResetRequest,
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=APIResponse[PaginatedData[UserResponse]])
async def list_users(
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页记录数"),
    keyword: str | None = Query(default=None, description="搜索关键词"),
    role: str | None = Query(default=None, description="角色筛选"),
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """用户列表（分页 + 搜索 + 筛选）。

    仅管理员可调用。
    """
    users, total = await user_service.list_users(
        db, page=page, page_size=page_size, keyword=keyword, role=role
    )

    items = [
        UserResponse(
            id=str(u.id),
            username=u.username,
            email=u.email,
            display_name=u.display_name,
            role=u.role,
            is_active=u.is_active,
            created_at=str(u.created_at) if u.created_at else None,
            updated_at=str(u.updated_at) if u.updated_at else None,
        )
        for u in users
    ]

    return APIResponse.ok(
        PaginatedData(items=items, total=total, page=page, page_size=page_size)
    )


@router.post("", response_model=APIResponse[UserResponse])
async def create_user(
    req: UserCreateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """创建用户。

    仅管理员可调用。用户名必须唯一。
    """
    user = await user_service.create_user(db, req)
    return APIResponse.ok(
        UserResponse(
            id=str(user.id),
            username=user.username,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            is_active=user.is_active,
            created_at=str(user.created_at),
            updated_at=str(user.updated_at),
        )
    )


@router.get("/{user_id}", response_model=APIResponse[UserResponse])
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """用户详情。

    仅管理员可调用。
    """
    user = await user_service.get_user(db, user_id)
    return APIResponse.ok(
        UserResponse(
            id=str(user.id),
            username=user.username,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            is_active=user.is_active,
            created_at=str(user.created_at) if user.created_at else None,
            updated_at=str(user.updated_at) if user.updated_at else None,
        )
    )


@router.put("/{user_id}", response_model=APIResponse[UserResponse])
async def update_user(
    user_id: str,
    req: UserUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """更新用户。

    仅管理员可调用。可更新邮箱、显示名、角色、启用状态。
    """
    user = await user_service.update_user(db, user_id, req)
    return APIResponse.ok(
        UserResponse(
            id=str(user.id),
            username=user.username,
            email=user.email,
            display_name=user.display_name,
            role=user.role,
            is_active=user.is_active,
            created_at=str(user.created_at) if user.created_at else None,
            updated_at=str(user.updated_at) if user.updated_at else None,
        )
    )


@router.delete("/{user_id}", response_model=APIResponse)
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """删除用户。

    仅管理员可调用。
    """
    await user_service.delete_user(db, user_id)
    return APIResponse.ok(message="用户已删除")


@router.put("/{user_id}/password", response_model=APIResponse)
async def reset_password(
    user_id: str,
    req: PasswordResetRequest,
    db: AsyncSession = Depends(get_db_session),
    admin: dict = Depends(get_current_admin),
):
    """重置用户密码。

    仅管理员可调用。
    """
    await user_service.reset_password(db, user_id, req.new_password)
    return APIResponse.ok(message="密码已重置")
