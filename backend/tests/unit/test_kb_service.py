"""测试 knowledge_base_service.py。"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.exceptions import NotFoundError
from app.models.knowledge_base import KnowledgeBase, KbQueryPermission
from app.schemas.knowledge_base import KnowledgeBaseCreate
from app.services.knowledge_base_service import KnowledgeBaseService


@pytest.fixture
def svc():
    return KnowledgeBaseService()


@pytest.fixture
def db():
    s = AsyncMock()
    s.add = MagicMock()
    s.delete = MagicMock()
    s.flush = AsyncMock()
    s.refresh = AsyncMock()
    return s


@pytest.fixture
def sample_kb():
    return KnowledgeBase(id="kb-1", name="Test KB", description="desc", visibility="private",
                         storage_limit_mb=10240, doc_count=0, total_size_bytes=0)


@pytest.mark.asyncio
class TestKB:
    async def test_create(self, svc, db):
        req = KnowledgeBaseCreate(name="Test", description="desc", visibility="private")
        kb = await svc.create(db, req, "user-1")
        assert kb.name == "Test"

    async def test_get_not_found(self, svc, db):
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError):
            await svc.get_kb(db, "nonexistent")

    async def test_list_empty(self, svc, db):
        # count mock
        c = MagicMock()
        c.scalar.return_value = 0
        db.execute.return_value = c
        kbs, total = await svc.list_kbs(db)
        assert total == 0


@pytest.mark.asyncio
class TestPermissions:
    async def test_grant_query(self, svc, db, sample_kb):
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = sample_kb
        db.execute.return_value = mock_r
        p = await svc.grant_query_permission(db, "kb-1", "user", "user-1", "admin-1")
        assert p.target_type == "user"

    async def test_grant_manage(self, svc, db, sample_kb):
        mock_r = MagicMock()
        mock_r.scalar_one_or_none.return_value = sample_kb
        db.execute.return_value = mock_r
        p = await svc.grant_manage_permission(db, "kb-1", "group", "g-1", "admin-1")
        assert p.target_type == "group"

    async def test_get_accessible_ids(self, svc, db):
        """权限并集计算"""
        # 第一次 execute: 公开KB IDs
        r1 = MagicMock()
        r1.all.return_value = [("pub-1",)]
        # 第二次: 用户组ID
        r2 = MagicMock()
        r2.all.return_value = [("g-1",)]
        # 第三次: 个人查询权限 IDs
        r3 = MagicMock()
        r3.all.return_value = [("kb-1",)]
        # 第四次: 组查询权限 IDs
        r4 = MagicMock()
        r4.all.return_value = [("kb-2",)]

        db.execute.side_effect = [r1, r2, r3, r4]

        ids = await svc.get_accessible_kb_ids(db, "user-1")
        # public(1) + user(1) + group(1) = 3
        assert len(ids) == 3

    async def test_can_manage_super_admin(self, svc, db):
        result = await svc.can_manage_kb(db, "kb-1", "admin-1", "super_admin")
        assert result is True
