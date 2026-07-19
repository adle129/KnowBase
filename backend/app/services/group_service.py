"""
用户组管理服务。
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictError, NotFoundError
from app.models.user import UserGroup, UserGroupMember
from app.schemas.group import GroupCreate, GroupUpdate


async def create_group(db: AsyncSession, req: GroupCreate, created_by: str) -> UserGroup:
    r = await db.execute(select(UserGroup).where(UserGroup.name == req.name))
    if r.scalar_one_or_none():
        raise ConflictError(f"用户组 '{req.name}' 已存在")
    g = UserGroup(name=req.name, description=req.description, created_by=created_by)
    db.add(g)
    await db.flush()
    await db.refresh(g)
    return g


async def list_groups(db: AsyncSession, page: int = 1, page_size: int = 20) -> tuple[list[UserGroup], int]:
    r = await db.execute(select(func.count(UserGroup.id)))
    total = r.scalar() or 0
    offset = (page - 1) * page_size
    r = await db.execute(
        select(UserGroup).order_by(UserGroup.created_at.desc()).offset(offset).limit(page_size)
    )
    return list(r.scalars().all()), total


async def get_group(db: AsyncSession, group_id: str) -> UserGroup:
    r = await db.execute(select(UserGroup).where(UserGroup.id == group_id))
    g = r.scalar_one_or_none()
    if not g:
        raise NotFoundError(f"用户组不存在: {group_id}")
    return g


async def update_group(db: AsyncSession, group_id: str, req: GroupUpdate) -> UserGroup:
    g = await get_group(db, group_id)
    if req.name is not None:
        g.name = req.name
    if req.description is not None:
        g.description = req.description
    await db.flush()
    await db.refresh(g)
    return g


async def delete_group(db: AsyncSession, group_id: str) -> None:
    g = await get_group(db, group_id)
    await db.delete(g)
    await db.flush()


async def add_member(db: AsyncSession, group_id: str, user_id: str) -> UserGroupMember:
    await get_group(db, group_id)
    r = await db.execute(
        select(UserGroupMember).where(
            UserGroupMember.group_id == group_id, UserGroupMember.user_id == user_id
        )
    )
    if r.scalar_one_or_none():
        raise ConflictError("该用户已在组中")
    m = UserGroupMember(group_id=group_id, user_id=user_id)
    db.add(m)
    await db.flush()
    await db.refresh(m)
    return m


async def remove_member(db: AsyncSession, group_id: str, user_id: str) -> None:
    r = await db.execute(
        select(UserGroupMember).where(
            UserGroupMember.group_id == group_id, UserGroupMember.user_id == user_id
        )
    )
    m = r.scalar_one_or_none()
    if not m:
        raise NotFoundError("该用户不在组中")
    await db.delete(m)
    await db.flush()


async def list_members(db: AsyncSession, group_id: str) -> list[UserGroupMember]:
    await get_group(db, group_id)
    r = await db.execute(
        select(UserGroupMember).where(UserGroupMember.group_id == group_id)
    )
    return list(r.scalars().all())
