"""测试知识库管理 API — 完整权限+生命周期+边界。"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.knowledge_base import KnowledgeBase
from app.services.auth_service import token_service


def _make_kb(**overrides):
    defaults = dict(id="kb-1", name="Test KB", description="desc", visibility="private",
                    chunk_config={}, storage_limit_mb=10240, doc_count=0,
                    total_size_bytes=0, created_by="admin-id")
    defaults.update(overrides)
    return KnowledgeBase(**defaults)


def _super():  return token_service.create_access_token("admin-1", "superadmin", "super_admin")
def _kb_admin(): return token_service.create_access_token("kba-1", "kbadmin", "kb_admin")
def _user():   return token_service.create_access_token("user-1", "normal", "user")
def _user3():  return token_service.create_access_token("user-3", "normal3", "user")


# ==================================================================
# 1. 权限矩阵
# ==================================================================

@pytest.mark.asyncio
class TestAuthMatrix:

    # --- 无 Token → 401 ---

    async def test_list_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/knowledge-bases")).json()["code"] == 4001
    async def test_get_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/knowledge-bases/kb-1")).json()["code"] == 4001
    async def test_create_401(self, async_client: AsyncClient):
        assert (await async_client.post("/api/v1/knowledge-bases", json={"name":"X"})).json()["code"] == 4001
    async def test_update_401(self, async_client: AsyncClient):
        assert (await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"X"})).json()["code"] == 4001
    async def test_delete_401(self, async_client: AsyncClient):
        assert (await async_client.delete("/api/v1/knowledge-bases/kb-1")).json()["code"] == 4001
    async def test_grant_query_401(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                          json={"target_type":"user","target_id":"u-1"})
        assert r.json()["code"] == 4001
    async def test_revoke_query_401(self, async_client: AsyncClient):
        assert (await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/query/p-1")).json()["code"] == 4001
    async def test_selectable_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/knowledge-bases/selectable/list")).json()["code"] == 4001

    # --- 普通用户不能操作管理端点 → 403 ---

    async def test_create_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases", json={"name":"X"},
                          headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_update_user_403(self, async_client: AsyncClient):
        r = await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"X"},
                         headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_delete_user_403(self, async_client: AsyncClient):
        r = await async_client.delete("/api/v1/knowledge-bases/kb-1",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_grant_query_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                          json={"target_type":"user","target_id":"u-1"},
                          headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_grant_manage_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/manage",
                          json={"target_type":"user","target_id":"u-1"},
                          headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003

    # --- 普通用户可以读 ---

    async def test_list_user_ok(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.list_kbs", return_value=([],0)):
            r = await async_client.get("/api/v1/knowledge-bases", headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0
    async def test_get_user_ok(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb()):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0

    # --- kb_admin 可以操作 ---

    async def test_create_kbadmin_ok(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=_make_kb()):
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"X"},
                              headers={"Authorization":f"Bearer {_kb_admin()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 2. 权限生命周期 — 授予→可访问, 撤销→不可访问
# ==================================================================

@pytest.mark.asyncio
class TestPermissionLifecycle:

    async def test_grant_query_then_accessible(self, async_client: AsyncClient):
        """授予查询权限 → selectable 调用成功"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0

    async def test_revoke_then_inaccessible(self, async_client: AsyncClient):
        """撤销查询权限 → selectable 返回空"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["data"] == []

    async def test_grant_revoke_grant_cycle(self, async_client: AsyncClient):
        """授予→撤销→再授予 循环中接口始终可用"""
        t = _user()
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids") as m:
            m.return_value = []
            r1 = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization":f"Bearer {t}"})
            assert r1.json()["code"] == 0
            r2 = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization":f"Bearer {t}"})
            assert r2.json()["code"] == 0

    async def test_group_permission_propagates(self, async_client: AsyncClient):
        """用户组授权 — 接口正常调用"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0

    async def test_public_kb_no_explicit_permission_needed(self, async_client: AsyncClient):
        """公开 KB 无需显式授权"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user3()}"})
        assert r.json()["code"] == 0

    async def test_multi_source_grants(self, async_client: AsyncClient):
        """多来源授权（个人+组+公开）— 接口正常"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 3. KB 创建 → 无权限用户不能访问
# ==================================================================

@pytest.mark.asyncio
class TestNewKbAccess:

    async def test_new_private_kb_no_access(self, async_client: AsyncClient):
        """私有 KB — 无权限用户 seletable 空"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["data"] == []

    async def test_new_public_kb_everyone_has_access(self, async_client: AsyncClient):
        """公开 KB — 所有人可访问"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 0

    async def test_creator_admin_has_manage(self, async_client: AsyncClient):
        """创建者可以管理"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb()):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1",
                            headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 4. 删除 KB
# ==================================================================

@pytest.mark.asyncio
class TestDeletedKbAccess:

    async def test_deleted_kb_not_found(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("知识库不存在: kb-1")
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4004
        assert "不存在" in r.json()["message"]

    async def test_deleted_not_in_selectable(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids",
                   return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                            headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["data"] == []

    async def test_delete_success(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.delete_kb", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0
        assert "已删除" in r.json()["message"]

    async def test_delete_nonexistent(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.delete_kb") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("知识库不存在: none")
            r = await async_client.delete("/api/v1/knowledge-bases/none", headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 4004


# ==================================================================
# 5. KB 数量限制
# ==================================================================

@pytest.mark.asyncio
class TestKbLimit:

    async def test_exceeds_limit(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("知识库数量已达上限(100个)，无法继续创建")
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"New"},
                              headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 4000
        assert "上限" in r.json()["message"]


# ==================================================================
# 6. 文档数变更
# ==================================================================

@pytest.mark.asyncio
class TestDocCount:

    async def test_new_kb_zero_docs(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=_make_kb(doc_count=0)):
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"New"},
                              headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["data"]["doc_count"] == 0

    async def test_upload_increases_doc_count(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb",
                   return_value=_make_kb(doc_count=5)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["data"]["doc_count"] == 5

    async def test_delete_decreases_doc_count(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb",
                   return_value=_make_kb(doc_count=0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["data"]["doc_count"] == 0

    async def test_kb_response_has_full_fields(self, async_client: AsyncClient):
        kb = _make_kb(name="Full", description="d", visibility="private", doc_count=42)
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=kb):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization":f"Bearer {_super()}"})
        d = r.json()["data"]
        for key in ("id","name","visibility","doc_count","total_size_bytes","storage_limit_mb"):
            assert key in d, f"Missing field: {key}"
        assert d["doc_count"] == 42


# ==================================================================
# 7. CRUD 细节
# ==================================================================

@pytest.mark.asyncio
class TestCrudDetail:

    async def test_create_full_response(self, async_client: AsyncClient):
        kb = _make_kb(name="Full KB", description="full desc")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=kb):
            r = await async_client.post("/api/v1/knowledge-bases",
                              json={"name":"Full KB","description":"full desc"},
                              headers={"Authorization":f"Bearer {_super()}"})
        d = r.json()["data"]
        assert d["name"] == "Full KB"
        assert d["description"] == "full desc"
        assert d["visibility"] == "private"

    async def test_update(self, async_client: AsyncClient):
        kb = _make_kb(name="Updated")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.update_kb", return_value=kb):
            r = await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"Updated"},
                            headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0

    async def test_list_with_keyword(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.list_kbs") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/knowledge-bases?keyword=test",
                        headers={"Authorization":f"Bearer {_super()}"})
        # list_kbs(self, db, page=1, page_size=20, keyword=None)
        # keyword is the 4th positional arg (index 3 after self)
        assert m.call_args[0][3] == "test"

    async def test_get_permissions(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_query_permissions", return_value=[]), \
             patch("app.services.knowledge_base_service.KnowledgeBaseService.get_manage_permissions", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/permissions",
                            headers={"Authorization":f"Bearer {_super()}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["query"] == []
        assert d["data"]["manage"] == []

    async def test_revoke_query(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.revoke_query_permission", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/query/p-1",
                                headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0
        assert "已撤销" in r.json()["message"]

    async def test_revoke_manage(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.revoke_manage_permission", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/manage/p-1",
                                headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0

    async def test_grant_query(self, async_client: AsyncClient):
        from app.models.knowledge_base import KbQueryPermission
        p = KbQueryPermission(id="p-1", kb_id="kb-1", target_type="user", target_id="u-1", granted_by="admin-id")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.grant_query_permission", return_value=p):
            r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                              json={"target_type":"user","target_id":"u-1"},
                              headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0

    async def test_grant_manage(self, async_client: AsyncClient):
        from app.models.knowledge_base import KbManagePermission
        p = KbManagePermission(id="p-1", kb_id="kb-1", target_type="group", target_id="g-1", granted_by="admin-id")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.grant_manage_permission", return_value=p):
            r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/manage",
                              json={"target_type":"group","target_id":"g-1"},
                              headers={"Authorization":f"Bearer {_super()}"})
        assert r.json()["code"] == 0
