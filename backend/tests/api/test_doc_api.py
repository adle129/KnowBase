"""测试文档 API — 完整权限 + 全场景 + 字段验证。"""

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
    """创建测试用 Document，支持覆盖任何字段。"""
    defaults = dict(
        id="d1", kb_id="kb-1", filename="test.txt", file_type="txt",
        file_size_bytes=100, file_hash="abc", language="zh", chunk_count=3,
        storage_path="/docs/test.txt", status="ready",
        fail_reason=None, retry_count=0, uploaded_by="admin-id",
    )
    defaults.update(overrides)
    return Document(**defaults)


def _sample_rb_item(**overrides):
    defaults = dict(
        id="rb-1", document_id="d1", kb_id="kb-1", filename="deleted.txt",
        file_size_bytes=100, deleted_by="admin-id",
    )
    defaults.update(overrides)
    return RecycleBin(**defaults)


# ===== 权限校验 =====

@pytest.mark.asyncio
class TestAuthorization:
    """权限校验 — 各端点对未认证/普通用户的拦截"""

    async def test_upload_unauthorized(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/documents/upload")
        assert r.json()["code"] == 4001

    async def test_upload_normal_user_forbidden(self, async_client: AsyncClient):
        """普通用户不能上传 — 需要管理员"""
        t = _token_user()
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/documents/upload",
                                    headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_delete_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.delete("/api/v1/documents/d1",
                                       headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_reprocess_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.post("/api/v1/documents/d1/reprocess",
                                     headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_recycle_bin_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.get("/api/v1/recycle-bin",
                                    headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_restore_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.post("/api/v1/recycle-bin/rb-1/restore",
                                     headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_permanent_delete_normal_user_forbidden(self, async_client: AsyncClient):
        t = _token_user()
        r = await async_client.delete("/api/v1/recycle-bin/rb-1",
                                       headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4003

    async def test_list_docs_normal_user_allowed(self, async_client: AsyncClient):
        """普通用户可以查看文档列表"""
        t = _token_user()
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([], 0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_get_doc_normal_user_allowed(self, async_client: AsyncClient):
        """普通用户可以查看文档详情"""
        t = _token_user()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0


# ===== 上传 =====

@pytest.mark.asyncio
class TestUpload:
    async def test_upload_success(self, async_client: AsyncClient):
        """正常上传 — 验证返回字段完整"""
        t = _token()
        d = _sample_doc(status="pending")
        with patch("app.services.document_service.DocumentService.upload", return_value=d):
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("test.txt", b"hello world", "text/plain")},
                headers={"Authorization": f"Bearer {t}"},
            )
        data = r.json()
        assert data["code"] == 0
        assert data["data"]["filename"] == "test.txt"
        assert data["data"]["status"] == "pending"
        assert data["data"]["file_type"] == "txt"
        assert data["data"]["file_size_bytes"] == 100
        assert data["data"]["kb_id"] == "kb-1"
        assert "id" in data["data"]
        assert "chunk_count" in data["data"]

    async def test_upload_empty_file(self, async_client: AsyncClient):
        """空文件 → 4000"""
        t = _token()
        with patch("app.services.document_service.DocumentService.upload") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("不能上传空文件")
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("empty.txt", b"", "text/plain")},
                headers={"Authorization": f"Bearer {t}"},
            )
        assert r.json()["code"] == 4000

    async def test_upload_unsupported_type(self, async_client: AsyncClient):
        """不支持的类型 → 4000"""
        t = _token()
        with patch("app.services.document_service.DocumentService.upload") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("不支持的文件类型: exe")
            r = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("virus.exe", b"xxx", "application/octet-stream")},
                headers={"Authorization": f"Bearer {t}"},
            )
        assert r.json()["code"] == 4000

    async def test_upload_duplicate_name_succeeds(self, async_client: AsyncClient):
        """同名文件可以上传（服务端去重用 file_hash）"""
        t = _token()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.upload") as m:
            m.return_value = d
            # 第一次
            r1 = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("same.txt", b"hello", "text/plain")},
                headers={"Authorization": f"Bearer {t}"},
            )
            # 第二次（同名）
            r2 = await async_client.post(
                "/api/v1/knowledge-bases/kb-1/documents/upload",
                files={"file": ("same.txt", b"hello", "text/plain")},
                headers={"Authorization": f"Bearer {t}"},
            )
        assert r1.json()["code"] == 0
        assert r2.json()["code"] == 0
        assert m.call_count == 2  # 两次都调用了 service


# ===== 列表与分页 =====

@pytest.mark.asyncio
class TestListDocs:
    async def test_list_empty(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([], 0)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        data = r.json()
        assert data["code"] == 0
        assert data["data"]["total"] == 0
        assert data["data"]["items"] == []

    async def test_list_pagination_default(self, async_client: AsyncClient):
        """默认分页 page=1 page_size=20"""
        t = _token()
        docs = [_sample_doc(id=f"d{i}") for i in range(5)]
        with patch("app.services.document_service.DocumentService.list_docs", return_value=(docs, 5)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        data = r.json()
        assert data["data"]["total"] == 5
        assert data["data"]["page"] == 1
        assert data["data"]["page_size"] == 20
        assert len(data["data"]["items"]) == 5

    async def test_list_custom_pagination(self, async_client: AsyncClient):
        """自定义分页参数"""
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs") as m:
            m.return_value = ([], 0)
            await async_client.get(
                "/api/v1/knowledge-bases/kb-1/documents?page=2&page_size=10",
                headers={"Authorization": f"Bearer {t}"},
            )
        # list_docs(self, db, kb_id, page, page_size, status=None)
        args = m.call_args[0]  # positional args
        assert args[2] == 2       # page
        assert args[3] == 10      # page_size

    async def test_list_by_status_ready(self, async_client: AsyncClient):
        """按 ready 状态筛选"""
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs") as m:
            m.return_value = ([], 0)
            await async_client.get(
                "/api/v1/knowledge-bases/kb-1/documents?status=ready",
                headers={"Authorization": f"Bearer {t}"},
            )
        # list_docs(self, db, kb_id, page, page_size, status=None)
        assert m.call_args[0][4] == "ready"  # status is 5th positional arg

    async def test_list_by_status_processing(self, async_client: AsyncClient):
        """按 processing 状态筛选"""
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs") as m:
            m.return_value = ([_sample_doc(id="dp", status="processing")], 1)
            r = await async_client.get(
                "/api/v1/knowledge-bases/kb-1/documents?status=processing",
                headers={"Authorization": f"Bearer {t}"},
            )
        assert r.json()["data"]["items"][0]["status"] == "processing"

    async def test_list_by_status_failed(self, async_client: AsyncClient):
        """按 failed 状态筛选"""
        t = _token()
        with patch("app.services.document_service.DocumentService.list_docs") as m:
            m.return_value = ([_sample_doc(id="df", status="failed", fail_reason="parse error")], 1)
            r = await async_client.get(
                "/api/v1/knowledge-bases/kb-1/documents?status=failed",
                headers={"Authorization": f"Bearer {t}"},
            )
        assert r.json()["data"]["total"] == 1
        assert r.json()["data"]["items"][0]["fail_reason"] == "parse error"

    async def test_list_response_fields(self, async_client: AsyncClient):
        """验证返回的文档包含所有必要字段"""
        t = _token()
        d = _sample_doc(language="en", chunk_count=7)
        with patch("app.services.document_service.DocumentService.list_docs", return_value=([d], 1)):
            r = await async_client.get("/api/v1/knowledge-bases/kb-1/documents",
                                        headers={"Authorization": f"Bearer {t}"})
        item = r.json()["data"]["items"][0]
        assert item["filename"] == "test.txt"
        assert item["file_type"] == "txt"
        assert item["status"] == "ready"
        assert item["language"] == "en"
        assert item["chunk_count"] == 7
        assert item["kb_id"] == "kb-1"
        assert "id" in item
        assert "file_size_bytes" in item
        assert "storage_path" in item


# ===== 文档详情 =====

@pytest.mark.asyncio
class TestGetDoc:
    async def test_get_doc_success(self, async_client: AsyncClient):
        t = _token()
        d = _sample_doc()
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        data = r.json()
        assert data["code"] == 0
        assert data["data"]["id"] == "d1"
        assert data["data"]["filename"] == "test.txt"

    async def test_get_doc_not_found(self, async_client: AsyncClient):
        """文档不存在 → 404"""
        t = _token()
        with patch("app.services.document_service.DocumentService.get_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.get("/api/v1/documents/non-existent",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_get_doc_status_processing(self, async_client: AsyncClient):
        """状态为 processing 的文档也可查看"""
        t = _token()
        d = _sample_doc(status="processing", chunk_count=0)
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["data"]["status"] == "processing"

    async def test_get_doc_status_failed_with_reason(self, async_client: AsyncClient):
        """failed 文档包含失败原因"""
        t = _token()
        d = _sample_doc(status="failed", fail_reason="Timeout after 600s", retry_count=3)
        with patch("app.services.document_service.DocumentService.get_doc", return_value=d):
            r = await async_client.get("/api/v1/documents/d1",
                                        headers={"Authorization": f"Bearer {t}"})
        data = r.json()["data"]
        assert data["status"] == "failed"
        assert data["fail_reason"] == "Timeout after 600s"
        assert data["retry_count"] == 3


# ===== 删除 =====

@pytest.mark.asyncio
class TestDelete:
    async def test_delete_success(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc", return_value=None):
            r = await async_client.delete("/api/v1/documents/d1",
                                           headers={"Authorization": f"Bearer {t}"})
        data = r.json()
        assert data["code"] == 0
        assert "回收站" in data["message"]

    async def test_delete_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.delete("/api/v1/documents/non-existent",
                                           headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_delete_twice(self, async_client: AsyncClient):
        """删两次 — 第二次找不到（已软删除）"""
        t = _token()
        with patch("app.services.document_service.DocumentService.delete_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = [None, NotFoundError("文档不存在: d1")]
            # 第一次成功
            r1 = await async_client.delete("/api/v1/documents/d1",
                                            headers={"Authorization": f"Bearer {t}"})
            assert r1.json()["code"] == 0
            # 第二次404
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
        assert r.json()["code"] == 0
        assert r.json()["data"]["status"] == "pending"

    async def test_reprocess_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.DocumentService.reprocess") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.post("/api/v1/documents/non-existent/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_reprocess_from_processing_rejected(self, async_client: AsyncClient):
        """processing 状态不能重新处理"""
        t = _token()
        with patch("app.services.document_service.DocumentService.reprocess") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("只有 failed 或 ready 状态的文档可重新处理，当前: processing")
            r = await async_client.post("/api/v1/documents/d1/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4000
        assert "failed 或 ready" in r.json()["message"]

    async def test_reprocess_from_failed_clears_reason(self, async_client: AsyncClient):
        """failed → reprocess 重置状态"""
        t = _token()
        d = _sample_doc(status="pending", retry_count=0, fail_reason=None)
        with patch("app.services.document_service.DocumentService.reprocess", return_value=d):
            r = await async_client.post("/api/v1/documents/d1/reprocess",
                                         headers={"Authorization": f"Bearer {t}"})
        data = r.json()["data"]
        assert data["status"] == "pending"
        assert data["retry_count"] == 0
        assert data["fail_reason"] is None


# ===== 回收站 =====

@pytest.mark.asyncio
class TestRecycleBin:
    async def test_list_empty(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.list_items", return_value=([], 0)):
            r = await async_client.get("/api/v1/recycle-bin",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["total"] == 0

    async def test_list_pagination(self, async_client: AsyncClient):
        """分页参数正确传递"""
        t = _token()
        with patch("app.services.document_service.RecycleBinService.list_items") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/recycle-bin?page=3&page_size=5",
                                    headers={"Authorization": f"Bearer {t}"})
        # list_items(self, db, page, page_size)
        args = m.call_args[0]
        assert args[1] == 3   # page
        assert args[2] == 5   # page_size

    async def test_restore_success(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.restore", return_value=None):
            r = await async_client.post("/api/v1/recycle-bin/rb-1/restore",
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert "已恢复" in r.json()["message"]

    async def test_restore_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.restore") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("回收站记录不存在: none")
            r = await async_client.post("/api/v1/recycle-bin/none/restore",
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_permanent_delete_success(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.permanent_delete", return_value=None):
            r = await async_client.delete("/api/v1/recycle-bin/rb-1",
                                           headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert "已永久删除" in r.json()["message"]

    async def test_permanent_delete_not_found(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.document_service.RecycleBinService.permanent_delete") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("回收站记录不存在: none")
            r = await async_client.delete("/api/v1/recycle-bin/none",
                                           headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004


# ===== 下载 =====

@pytest.mark.asyncio
class TestDownload:
    async def test_download_not_found(self, async_client: AsyncClient):
        """下载不存在的文档 → 404（当前未实现 download endpoint，验证文档不存在语义）"""
        t = _token()
        # 当前 /documents/{id}/download 未实现，验证 get_doc 在 docs 不存在时返回 404
        with patch("app.services.document_service.DocumentService.get_doc") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("文档不存在: none")
            r = await async_client.get("/api/v1/documents/non-existent",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004
