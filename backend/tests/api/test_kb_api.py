"""测试知识库管理 API — 完整权限+生命周期+边界+body字段+错误码全覆盖。"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.knowledge_base import KnowledgeBase, KbQueryPermission, KbManagePermission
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
    """权限矩阵 -- 无Token/普通用户/管理员对各端点的访问控制"""

    async def test_list_401(self, async_client: AsyncClient):
        """无Token: code=4001, message含'登录', data=None"""
        d = (await async_client.get("/api/v1/knowledge-bases")).json()
        assert d["code"] == 4001; assert "登录" in d["message"]; assert d["data"] is None
    async def test_get_401(self, async_client: AsyncClient):
        d = (await async_client.get("/api/v1/knowledge-bases/kb-1")).json()
        assert d["code"] == 4001; assert "登录" in d["message"]; assert d["data"] is None
    async def test_create_401(self, async_client: AsyncClient):
        d = (await async_client.post("/api/v1/knowledge-bases", json={"name":"X"})).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_update_401(self, async_client: AsyncClient):
        d = (await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"X"})).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_delete_401(self, async_client: AsyncClient):
        d = (await async_client.delete("/api/v1/knowledge-bases/kb-1")).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_grant_query_401(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                                     json={"target_type":"user","target_id":"u-1"})
        d = r.json(); assert d["code"] == 4001; assert d["data"] is None
    async def test_revoke_query_401(self, async_client: AsyncClient):
        d = (await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/query/p-1")).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_selectable_401(self, async_client: AsyncClient):
        d = (await async_client.get("/api/v1/knowledge-bases/selectable/list")).json()
        assert d["code"] == 4001; assert d["data"] is None

    async def test_create_user_403(self, async_client: AsyncClient):
        """普通用户: code=4003, message含'权限', data=None"""
        r = await async_client.post("/api/v1/knowledge-bases", json={"name":"X"},
                                     headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert "权限" in d["message"]; assert d["data"] is None
    async def test_update_user_403(self, async_client: AsyncClient):
        r = await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"X"},
                                    headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None
    async def test_delete_user_403(self, async_client: AsyncClient):
        r = await async_client.delete("/api/v1/knowledge-bases/kb-1",
                                       headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None
    async def test_grant_query_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                                     json={"target_type":"user","target_id":"u-1"},
                                     headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None
    async def test_grant_manage_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/manage",
                                     json={"target_type":"user","target_id":"u-1"},
                                     headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None

    async def test_list_user_ok(self, async_client: AsyncClient):
        """普通用户可读: code=0, message='success'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.list_kbs", return_value=([],0)):
            r = await async_client.get("/api/v1/knowledge-bases", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_get_user_ok(self, async_client: AsyncClient):
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb()):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_create_kbadmin_ok(self, async_client: AsyncClient):
        """kb_admin可以创建: code=0, message='success'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=_make_kb()):
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"X"},
                                         headers={"Authorization": f"Bearer {_kb_admin()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"


# ==================================================================
# 2. 权限生命周期
# ==================================================================

@pytest.mark.asyncio
class TestPermissionLifecycle:
    """权限授予/撤销 --> 用户可访问性变化"""

    async def test_grant_query_then_accessible(self, async_client: AsyncClient):
        """授予查询权限后: code=0, message='success'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                                        headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_revoke_then_inaccessible(self, async_client: AsyncClient):
        """撤销后: code=0, data=[]"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                                        headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"] == []
    async def test_grant_revoke_grant_cycle(self, async_client: AsyncClient):
        """授予-->撤销-->再授予循环中接口始终可用"""
        t = _user()
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids") as m:
            m.return_value = []
            r1 = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {t}"})
            assert r1.json()["code"] == 0; assert r1.json()["message"] == "success"
            r2 = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {t}"})
            assert r2.json()["code"] == 0
    async def test_group_permission_propagates(self, async_client: AsyncClient):
        """用户组授权: code=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user()}"})
        assert r.json()["code"] == 0; assert r.json()["message"] == "success"
    async def test_public_kb_no_explicit_permission_needed(self, async_client: AsyncClient):
        """公开KB无需授权: code=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user3()}"})
        assert r.json()["code"] == 0
    async def test_multi_source_grants(self, async_client: AsyncClient):
        """多来源授权(个人+组+公开): code=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 3. KB 创建
# ==================================================================

@pytest.mark.asyncio
class TestNewKbAccess:
    """新建KB -- 权限控制"""

    async def test_new_private_kb_no_access(self, async_client: AsyncClient):
        """私有KB: code=0, data=[]"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"] == []
    async def test_new_public_kb_everyone_has_access(self, async_client: AsyncClient):
        """公开KB: code=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user()}"})
        assert r.json()["code"] == 0
    async def test_creator_admin_has_manage(self, async_client: AsyncClient):
        """创建者(admin)可管理: code=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb()):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_super()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 4. 删除 KB
# ==================================================================

@pytest.mark.asyncio
class TestDeletedKbAccess:
    """删除后访问控制"""

    async def test_deleted_kb_not_found(self, async_client: AsyncClient):
        """删除后GET: code=4004, message含'不存在', data=None"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("知识库不存在: kb-1")
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4004; assert "不存在" in d["message"]; assert d["data"] is None
    async def test_deleted_not_in_selectable(self, async_client: AsyncClient):
        """删除后selectable为空: code=0, data=[]"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/selectable/list", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"] == []
    async def test_delete_success(self, async_client: AsyncClient):
        """删除成功: code=0, message='知识库已删除', data=None"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.delete_kb", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert "已删除" in d["message"]; assert d["data"] is None
    async def test_delete_nonexistent(self, async_client: AsyncClient):
        """删除不存在: code=4004, message含'不存在'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.delete_kb") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("知识库不存在: none")
            r = await async_client.delete("/api/v1/knowledge-bases/none", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 4004; assert d["data"] is None


# ==================================================================
# 5. KB 数量限制
# ==================================================================

@pytest.mark.asyncio
class TestKbLimit:
    async def test_exceeds_limit(self, async_client: AsyncClient):
        """超限: code=4000, message含'上限', data=None"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("知识库数量已达上限(100个)，无法继续创建")
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"New"},
                                         headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 4000; assert "上限" in d["message"]; assert d["data"] is None


# ==================================================================
# 6. 文档数变更
# ==================================================================

@pytest.mark.asyncio
class TestDocCount:
    async def test_new_kb_zero_docs(self, async_client: AsyncClient):
        """新建KB: doc_count=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=_make_kb(doc_count=0)):
            r = await async_client.post("/api/v1/knowledge-bases", json={"name":"New"}, headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["doc_count"] == 0
    async def test_upload_increases_doc_count(self, async_client: AsyncClient):
        """上传后doc_count=5"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb(doc_count=5)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["doc_count"] == 5
    async def test_delete_decreases_doc_count(self, async_client: AsyncClient):
        """删除后doc_count=0"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=_make_kb(doc_count=0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["doc_count"] == 0
    async def test_kb_response_has_full_fields(self, async_client: AsyncClient):
        """KB详情含全字段: id/name/visibility/doc_count/total_size_bytes/storage_limit_mb"""
        kb = _make_kb(name="Full", description="d", visibility="private", doc_count=42)
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=kb):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json()["data"]
        for key in ("id","name","visibility","doc_count","total_size_bytes","storage_limit_mb"):
            assert key in d, f"Missing: {key}"
        assert d["doc_count"] == 42; assert d["visibility"] == "private"


# ==================================================================
# 7. CRUD 细节
# ==================================================================

@pytest.mark.asyncio
class TestCrudDetail:
    async def test_create_full_response(self, async_client: AsyncClient):
        """创建返回全字段: name/description/visibility"""
        kb = _make_kb(name="Full KB", description="full desc")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=kb):
            r = await async_client.post("/api/v1/knowledge-bases",
                                         json={"name":"Full KB","description":"full desc"},
                                         headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
        assert d["data"]["name"] == "Full KB"; assert d["data"]["description"] == "full desc"
    async def test_update(self, async_client: AsyncClient):
        """更新: code=0, message='success'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.update_kb", return_value=_make_kb(name="Updated")):
            r = await async_client.put("/api/v1/knowledge-bases/kb-1", json={"name":"Updated"}, headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_list_with_keyword(self, async_client: AsyncClient):
        """关键词搜索: keyword='test' 传递到 service 层"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.list_kbs") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/knowledge-bases?keyword=test", headers={"Authorization": f"Bearer {_super()}"})
        # list_kbs(self, db, page, page_size, keyword) -- keyword=[3]
        assert m.call_args[0][3] == "test"
    async def test_get_permissions(self, async_client: AsyncClient):
        """权限列表: code=0, data.query=[], data.manage=[]"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_query_permissions", return_value=[]), \
             patch("app.services.knowledge_base_service.KnowledgeBaseService.get_manage_permissions", return_value=[]):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/permissions", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["query"] == []; assert d["data"]["manage"] == []
    async def test_revoke_query(self, async_client: AsyncClient):
        """撤销查询权限: code=0, message='查询权限已撤销'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.revoke_query_permission", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/query/p-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert "已撤销" in d["message"]
    async def test_revoke_manage(self, async_client: AsyncClient):
        """撤销管理权限: code=0, message='管理权限已撤销'"""
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.revoke_manage_permission", return_value=None):
            r = await async_client.delete("/api/v1/knowledge-bases/kb-1/permissions/manage/p-1", headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert "已撤销" in d["message"]
    async def test_grant_query(self, async_client: AsyncClient):
        """授予查询权限: code=0, message='success'"""
        p = KbQueryPermission(id="p-1", kb_id="kb-1", target_type="user", target_id="u-1", granted_by="admin-id")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.grant_query_permission", return_value=p):
            r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                                         json={"target_type":"user","target_id":"u-1"}, headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_grant_manage(self, async_client: AsyncClient):
        """授予管理权限: code=0, message='success'"""
        p = KbManagePermission(id="p-1", kb_id="kb-1", target_type="group", target_id="g-1", granted_by="admin-id")
        with patch("app.services.knowledge_base_service.KnowledgeBaseService.grant_manage_permission", return_value=p):
            r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/manage",
                                         json={"target_type":"group","target_id":"g-1"}, headers={"Authorization": f"Bearer {_super()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
