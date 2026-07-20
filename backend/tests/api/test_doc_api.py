"""测试文档 API — 完整权限+body字段+错误码全覆盖。"""

from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient

from app.models.document import Document, RecycleBin
from app.services.auth_service import token_service


def _token(role="super_admin"):
    return token_service.create_access_token("admin-id", "admin", role)


def _token_user():
    return token_service.create_access_token("user-1", "normal", "user")


def _sample_doc(**overrides):
    defaults = dict(id="d1", kb_id="kb-1", filename="test.txt", file_type="txt",
                    file_size_bytes=100, file_hash="abc", language="zh", chunk_count=3,
                    storage_path="/docs/test.txt", status="ready",
                    fail_reason=None, retry_count=0, uploaded_by="admin-id")
    defaults.update(overrides)
    return Document(**defaults)


# ===== 权限校验 =====

@pytest.mark.asyncio
class TestAuthorization:
    """权限校验 -- 未认证/普通用户对各端点的访问控制"""

    async def test_upload_unauthorized(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/documents/upload")
        d = r.json()
        assert d["code"] == 4001
        assert d["data"] is None

    async def test_upload_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/documents/upload",
                                    headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_delete_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.delete("/api/v1/documents/d1",
                                       headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_reprocess_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.post("/api/v1/documents/d1/reprocess",
                                     headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_recycle_bin_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.get("/api/v1/recycle-bin",
                                    headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_restore_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.post("/api/v1/recycle-bin/rb-1/restore",
                                     headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_permanent_delete_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.delete("/api/v1/recycle-bin/rb-1",
                                       headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None

    async def test_list_docs_normal_user_allowed(self, async_client: AsyncClient):
        t = _token_user()
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([], 0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"

    async def test_get_doc_normal_user_allowed(self, async_client: AsyncClient):
        t = _token_user()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["filename"] == "test.txt"


# ===== 上传 =====

@pytest.mark.asyncio
class TestUpload:
    async def test_upload_success(self, async_client: AsyncClient):
        """上传成功: code=0, message=success, data含filename/status/file_type/file_size_bytes/kb_id"""
        t = _token()
        d = _sample_doc(status="pending")
        with patch("app.services.document_service.DocumentService.upload", return_value=d):
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("test.txt", b"hello world", "text/plain")},
                headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["message"] == "success"
        assert b["data"]["filename"] == "test.txt"
        assert b["data"]["status"] == "pending"
        assert b["data"]["file_type"] == "txt"
        assert b["data"]["file_size_bytes"] == 100
        assert b["data"]["kb_id"] == "kb-1"
        assert "id" in b["data"]
        assert "chunk_count" in b["data"]

    async def test_upload_empty_file(self, async_client: AsyncClient):
        """空文件 --> code=4000, message含'空文件', data=None"""
        t = _token()
        with patch("app.services.document_service.DocumentService.upload") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("不能上传空文件")
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("empty.txt", b"", "text/plain")},
                headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4000
        assert "空文件" in b["message"]
        assert b["data"] is None

    async def test_upload_unsupported_type(self, async_client: AsyncClient):
        """不支持的类型 --> code=4000, message含'不支持'"""
        t = _token()
        with patch("app.services.document_service.DocumentService.upload") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("不支持的文件类型: exe")
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("virus.exe", b"xxx", "application/octet-stream")},
                headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4000
        assert "不支持" in b["message"]
        assert b["data"] is None

    async def test_upload_duplicate_name_succeeds(self, async_client: AsyncClient):
        """同名文件可以上传(去重用file_hash而非文件名), 两次调用均返回成功"""
        t = _token()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.upload") as m:
            m.return_value = d
            r1 = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("same.txt", b"hello", "text/plain")},
                headers={"Authorization": f"Bearer {t}"})
            r2 = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("same.txt", b"hello", "text/plain")},
                headers={"Authorization": f"Bearer {t}"})
        assert r1.json()["code"] == 0
        assert r2.json()["code"] == 0
        assert m.call_count == 2


# ===== 列表与分页 =====

@pytest.mark.asyncio
class TestListDocs:
    async def test_list_empty(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([], 0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["total"] == 0
        assert b["data"]["items"] == []

    async def test_list_pagination_default(self, async_client: AsyncClient):
        """默认分页: page=1, page_size=20"""
        t = _token()
        docs = [_sample_doc(id=f"d{i}") for i in range(5)]
        with patch("app.services.document_service.DocumentService.list_docs", return_value=(docs, 5)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["data"]["total"] == 5
        assert b["data"]["page"] == 1
        assert b["data"]["page_size"] == 20
        assert len(b["data"]["items"]) == 5

    async def test_list_by_status_failed(self, async_client: AsyncClient):
        """failed 状态筛选: data.items[0].fail_reason='parse error'"""
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs") as m:
            m.return_value = ([_sample_doc(id="df", status="failed", fail_reason="parse error")], 1)
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents?status=failed",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["data"]["total"] == 1
        assert b["data"]["items"][0]["status"] == "failed"
        assert b["data"]["items"][0]["fail_reason"] == "parse error"

    async def test_list_response_fields(self, async_client: AsyncClient):
        """验证返回字段: filename/file_type/status/language/chunk_count/kb_id"""
        t = _token()
        d = _sample_doc(language="en", chunk_count=7)
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([d], 1)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        item = r.json()["data"]["items"][0]
        for key in ("id", "filename", "file_type", "status", "language",
                     "chunk_count", "kb_id", "file_size_bytes", "storage_path"):
            assert key in item, f"Missing field: {key}"
        assert item["language"] == "en"
        assert item["chunk_count"] == 7


# ===== 文档详情 =====

@pytest.mark.asyncio
class TestGetDoc:
    async def test_get_doc_success(self, async_client: AsyncClient):
        t = _token()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["id"] == "d1"

    async def test_get_doc_not_found(self, async_client: AsyncClient):
        """文档不存在 --> code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.document_service.DocumentService.get_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.get("/api/v1/documents/non-existent",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4004
        assert "不存在" in b["message"]
        assert b["data"] is None


# ===== 删除 =====

@pytest.mark.asyncio
class TestDelete:
    async def test_delete_success(self, async_client: AsyncClient):
        """删除成功: code=0, message='已移入回收站', data=None"""
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc", return_value=None):
            r = await async_client.delete("/api/v1/documents/d1",
                                           headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert "回收站" in b["message"]
        assert b["data"] is None

    async def test_delete_not_found(self, async_client: AsyncClient):
        """删除不存在 --> code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.delete("/api/v1/documents/non-existent",
                                           headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4004
        assert b["data"] is None

    async def test_delete_twice(self, async_client: AsyncClient):
        """删两次: 第一次code=0, 第二次code=4004"""
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = [None, NotFoundError("文档不存在: d1")]
            r1 = await async_client.delete("/api/v1/documents/d1",
                                            headers={"Authorization": f"Bearer {t}"})
            assert r1.json()["code"] == 0
            r2 = await async_client.delete("/api/v1/documents/d1",
                                            headers={"Authorization": f"Bearer {t}"})
            assert r2.json()["code"] == 4004


# ===== 重新处理 =====

@pytest.mark.asyncio
class TestReprocess:
    async def test_reprocess_success(self, async_client: AsyncClient):
        t = _token()
        d = _sample_doc(status="pending")
        with patch("app.services.document_service.DocumentService.reprocess", return_value=d):
            r = await async_client.post("/api/v1/documents/d1/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["status"] == "pending"

    async def test_reprocess_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.reprocess") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.post("/api/v1/documents/non-existent/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4004
        assert b["data"] is None

    async def test_reprocess_from_processing_rejected(self, async_client: AsyncClient):
        """processing 状态拒绝 --> code=4000, message含'failed 或 ready'"""
        t = _token()
        with patch("app.services.document_service.DocumentService.reprocess") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("只有 failed 或 ready 状态的文档可重新处理，当前: processing")
            r = await async_client.post("/api/v1/documents/d1/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4000
        assert "failed 或 ready" in b["message"]
        assert b["data"] is None


# ===== 回收站 =====

@pytest.mark.asyncio
class TestRecycleBin:
    async def test_list_empty(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.list_items", return_value=([], 0)):
            r = await async_client.get("/api/v1/recycle-bin",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["total"] == 0

    async def test_restore_success(self, async_client: AsyncClient):
        """恢复: code=0, message='已恢复', data=None"""
        t = _token()
        with patch("app.services.document_service.RecycleBinService.restore", return_value=None):
            r = await async_client.post("/api/v1/recycle-bin/rb-1/restore",
                                         headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert "已恢复" in b["message"]
        assert b["data"] is None

    async def test_restore_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.restore") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("回收站记录不存在: none")
            r = await async_client.post("/api/v1/recycle-bin/none/restore",
                                         headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4004
        assert b["data"] is None

    async def test_permanent_delete_success(self, async_client: AsyncClient):
        """永久删除: code=0, message='已永久删除'"""
        t = _token()
        with patch("app.services.document_service.RecycleBinService.permanent_delete", return_value=None):
            r = await async_client.delete("/api/v1/recycle-bin/rb-1",
                                           headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert "已永久删除" in b["message"]
        assert b["data"] is None

    async def test_permanent_delete_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.permanent_delete") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("回收站记录不存在: none")
            r = await async_client.delete("/api/v1/recycle-bin/none",
                                           headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 4004
        assert b["data"] is None
