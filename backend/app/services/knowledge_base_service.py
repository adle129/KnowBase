"""
知识库管理服务。

提供 KB CRUD、权限管理（查询/管理独立授予）、权限并集计算。
"""

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError
from app.models.knowledge_base import (
    KnowledgeBase,
    KbManagePermission,
    KbQueryPermission,
)
from app.schemas.knowledge_base import KnowledgeBaseCreate, KnowledgeBaseUpdate


class KnowledgeBaseService:
    """知识库服务。"""

    # ===== CRUD =====

    async def create(self, db: AsyncSession, req: KnowledgeBaseCreate, created_by: str) -> KnowledgeBase:
        kb = KnowledgeBase(
            name=req.name,
            description=req.description,
            visibility=req.visibility,
            created_by=created_by,
        )
        db.add(kb)
        await db.flush()
        await db.refresh(kb)
        return kb

    async def list_kbs(
        self, db: AsyncSession, page: int = 1, page_size: int = 20,
        keyword: str | None = None,
    ) -> tuple[list[KnowledgeBase], int]:
        stmt = select(KnowledgeBase)
        cnt = select(func.count(KnowledgeBase.id))
        if keyword:
            pattern = f"%{keyword}%"
            stmt = stmt.where(KnowledgeBase.name.ilike(pattern))
            cnt = cnt.where(KnowledgeBase.name.ilike(pattern))
        r = await db.execute(cnt)
        total = r.scalar() or 0
        offset = (page - 1) * page_size
        stmt = stmt.order_by(KnowledgeBase.created_at.desc()).offset(offset).limit(page_size)
        r = await db.execute(stmt)
        return list(r.scalars().all()), total

    async def get_kb(self, db: AsyncSession, kb_id: str) -> KnowledgeBase:
        r = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
        kb = r.scalar_one_or_none()
        if not kb:
            raise NotFoundError(f"知识库不存在: {kb_id}")
        return kb

    async def update_kb(self, db: AsyncSession, kb_id: str, req: KnowledgeBaseUpdate) -> KnowledgeBase:
        kb = await self.get_kb(db, kb_id)
        vals = {}
        if req.name is not None: vals["name"] = req.name
        if req.description is not None: vals["description"] = req.description
        if req.visibility is not None: vals["visibility"] = req.visibility
        if req.storage_limit_mb is not None: vals["storage_limit_mb"] = req.storage_limit_mb
        if req.chunk_config is not None: vals["chunk_config"] = req.chunk_config
        if vals:
            await db.execute(update(KnowledgeBase).where(KnowledgeBase.id == kb_id).values(**vals))
            await db.flush()
            await db.refresh(kb)
        return kb

    async def delete_kb(self, db: AsyncSession, kb_id: str) -> None:
        kb = await self.get_kb(db, kb_id)
        await db.delete(kb)
        await db.flush()

    # ===== 权限 =====

    async def grant_query_permission(
        self, db: AsyncSession, kb_id: str, target_type: str, target_id: str, granted_by: str
    ) -> KbQueryPermission:
        await self.get_kb(db, kb_id)
        perm = KbQueryPermission(kb_id=kb_id, target_type=target_type, target_id=target_id, granted_by=granted_by)
        db.add(perm)
        await db.flush()
        await db.refresh(perm)
        return perm

    async def grant_manage_permission(
        self, db: AsyncSession, kb_id: str, target_type: str, target_id: str, granted_by: str
    ) -> KbManagePermission:
        await self.get_kb(db, kb_id)
        perm = KbManagePermission(kb_id=kb_id, target_type=target_type, target_id=target_id, granted_by=granted_by)
        db.add(perm)
        await db.flush()
        await db.refresh(perm)
        return perm

    async def revoke_query_permission(self, db: AsyncSession, perm_id: str) -> None:
        r = await db.execute(select(KbQueryPermission).where(KbQueryPermission.id == perm_id))
        perm = r.scalar_one_or_none()
        if not perm:
            raise NotFoundError(f"权限记录不存在: {perm_id}")
        await db.delete(perm)
        await db.flush()

    async def revoke_manage_permission(self, db: AsyncSession, perm_id: str) -> None:
        r = await db.execute(select(KbManagePermission).where(KbManagePermission.id == perm_id))
        perm = r.scalar_one_or_none()
        if not perm:
            raise NotFoundError(f"权限记录不存在: {perm_id}")
        await db.delete(perm)
        await db.flush()

    async def get_query_permissions(self, db: AsyncSession, kb_id: str) -> list[KbQueryPermission]:
        r = await db.execute(select(KbQueryPermission).where(KbQueryPermission.kb_id == kb_id))
        return list(r.scalars().all())

    async def get_manage_permissions(self, db: AsyncSession, kb_id: str) -> list[KbManagePermission]:
        r = await db.execute(select(KbManagePermission).where(KbManagePermission.kb_id == kb_id))
        return list(r.scalars().all())

    # ===== 权限计算 =====

    async def get_accessible_kb_ids(
        self, db: AsyncSession, user_id: str
    ) -> list[str]:
        """计算用户可查询的知识库ID列表（个人权限 ∪ 组权限 + 公开KB）。"""
        # 公开 KB
        r = await db.execute(select(KnowledgeBase.id).where(KnowledgeBase.visibility == "public"))
        public_ids = [row[0] for row in r.all()]

        # 用户所属组 ID
        from app.models.user import UserGroupMember
        r = await db.execute(
            select(UserGroupMember.group_id).where(UserGroupMember.user_id == user_id)
        )
        group_ids = [row[0] for row in r.all()]

        # 个人直接查询权限
        r = await db.execute(
            select(KbQueryPermission.kb_id).where(
                KbQueryPermission.target_type == "user", KbQueryPermission.target_id == user_id
            )
        )
        user_kb_ids = [row[0] for row in r.all()]

        # 所属组查询权限
        group_kb_ids = []
        if group_ids:
            r = await db.execute(
                select(KbQueryPermission.kb_id).where(
                    KbQueryPermission.target_type == "group",
                    KbQueryPermission.target_id.in_(group_ids),
                )
            )
            group_kb_ids = [row[0] for row in r.all()]

        # 并集
        all_ids = set(public_ids) | set(user_kb_ids) | set(group_kb_ids)
        return list(all_ids)

    async def can_manage_kb(self, db: AsyncSession, kb_id: str, user_id: str, user_role: str) -> bool:
        """检查用户是否可管理某知识库。"""
        if user_role == "super_admin":
            return True
        from app.models.user import UserGroupMember
        r = await db.execute(
            select(UserGroupMember.group_id).where(UserGroupMember.user_id == user_id)
        )
        group_ids = [row[0] for row in r.all()]
        # 个人管理权限
        r = await db.execute(
            select(KbManagePermission.id).where(
                KbManagePermission.kb_id == kb_id,
                KbManagePermission.target_type == "user",
                KbManagePermission.target_id == user_id,
            )
        )
        if r.scalar_one_or_none():
            return True
        # 组管理权限
        if group_ids:
            r = await db.execute(
                select(KbManagePermission.id).where(
                    KbManagePermission.kb_id == kb_id,
                    KbManagePermission.target_type == "group",
                    KbManagePermission.target_id.in_(group_ids),
                )
            )
            if r.scalar_one_or_none():
                return True
        return False


kb_service = KnowledgeBaseService()
