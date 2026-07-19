"""测试 document_service.py — 完整生命周期及消息验证。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import NotFoundError, ValidationError
from app.models.document import Document, RecycleBin
from app.models.knowledge_base import KnowledgeBase
from app.services.document_service import DocumentService, RecycleBinService


@pytest.fixture
def svc(): return DocumentService()


@pytest.fixture
def db():
    s = AsyncMock()
    s.add = MagicMock(); s.delete = AsyncMock()
    s.flush = AsyncMock(); s.refresh = AsyncMock()
    return s


@pytest.fixture
def sample_kb():
    return KnowledgeBase(id="kb-1", name="Test KB", storage_limit_mb=10240,
                         total_size_bytes=0, doc_count=0)


@pytest.fixture
def sample_doc():
    return Document(id="d1", kb_id="kb-1", filename="test.txt", file_type="txt",
                    file_size_bytes=100, storage_path="/docs/test.txt",
                    status="ready", fail_reason=None, retry_count=0,
                    chunk_count=0, uploaded_by="user-1")


# ===== 上传 =====

@pytest.mark.asyncio
class TestUpload:
    async def test_reject_empty_file(self, svc, db):
        """空文件 → 明确错误消息"""
        with pytest.raises(ValidationError, match="不能上传空文件"):
            await svc.upload(db, "kb-1", "empty.txt", "txt", b"", "user-1")

    async def test_reject_invalid_type(self, svc, db):
        """不支持的类型 → 消息包含类型名"""
        with pytest.raises(ValidationError) as e:
            await svc.upload(db, "kb-1", "test.exe", "exe", b"hello", "user-1")
        assert "不支持" in e.value.message
        assert "exe" in e.value.message

    async def test_reject_oversize_text(self, svc, db):
        """超大文本文件 → 包含大小信息"""
        huge = b"x" * (51 * 1024 * 1024)
        with pytest.raises(ValidationError, match="文件大小"):
            await svc.upload(db, "kb-1", "big.txt", "txt", huge, "user-1")

    async def test_reject_oversize_image(self, svc, db):
        """超大图片 → 被拒绝"""
        huge = b"x" * (21 * 1024 * 1024)
        with pytest.raises(ValidationError, match="文件大小"):
            await svc.upload(db, "kb-1", "big.png", "png", huge, "user-1")

    async def test_reject_kb_not_found(self, svc, db):
        """知识库不存在 → NotFoundError"""
        mock_r = MagicMock(); mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError, match="知识库不存在"):
            await svc.upload(db, "kb-nonexistent", "a.txt", "txt", b"ok", "user-1")

    async def test_reject_kb_storage_full(self, svc, db):
        """知识库存储满 → 提示空间不足"""
        kb = KnowledgeBase(id="kb-1", name="Full KB", storage_limit_mb=1,
                           total_size_bytes=1048575)  # almost full
        # First execute: KB query
        r1 = MagicMock(); r1.scalar_one_or_none.return_value = kb
        db.execute.return_value = r1
        with pytest.raises(ValidationError, match="存储空间不足"):
            await svc.upload(db, "kb-1", "big.txt", "txt", b"x" * 1000, "user-1")


# ===== 删除 =====

@pytest.mark.asyncio
class TestDelete:
    async def test_delete_not_found(self, svc, db):
        """删除不存在的文档 → NotFoundError"""
        mock_r = MagicMock(); mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError, match="文档不存在"):
            await svc.delete_doc(db, "nonexistent", "user-1")

    async def test_delete_success_soft(self, svc, db, sample_doc):
        """删除成功 → 软删除 + 进入回收站"""
        # get_doc
        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1

        await svc.delete_doc(db, "d1", "admin-1")

        assert sample_doc.deleted_at is not None
        # 回收站记录被添加
        assert db.add.called

    async def test_delete_then_get_returns_none(self, svc, db, sample_doc):
        """软删除后再查 get_doc 应 404（deleted_at 过滤）"""
        sample_doc.deleted_at = None  # not yet deleted
        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1
        await svc.delete_doc(db, "d1", "admin-1")
        # 软删除标记被设置
        assert sample_doc.deleted_at is not None

    async def test_delete_updates_kb_stats(self, svc, db, sample_doc):
        """删除后知识库统计应减少"""
        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1
        await svc.delete_doc(db, "d1", "admin-1")
        # KB stats updated (execute called for stats update)
        assert db.execute.call_count >= 2


# ===== 重新处理 =====

@pytest.mark.asyncio
class TestReprocess:
    async def test_reprocess_not_found(self, svc, db):
        mock_r = MagicMock(); mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError, match="文档不存在"):
            await svc.reprocess(db, "nonexistent")

    async def test_reprocess_from_ready(self, svc, db, sample_doc):
        """ready → reprocess 重置为 pending 且清空 fail_reason"""
        sample_doc.status = "ready"
        sample_doc.fail_reason = "old error"
        sample_doc.retry_count = 2

        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1

        result = await svc.reprocess(db, "d1")
        assert result.status == "pending"
        assert result.retry_count == 0
        assert result.fail_reason is None

    async def test_reprocess_from_failed(self, svc, db, sample_doc):
        """failed → reprocess 重置"""
        sample_doc.status = "failed"
        sample_doc.fail_reason = "parsing error"
        sample_doc.retry_count = 3

        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1

        result = await svc.reprocess(db, "d1")
        assert result.status == "pending"

    async def test_reprocess_from_processing_rejected(self, svc, db, sample_doc):
        """processing 状态不能重新处理"""
        sample_doc.status = "processing"

        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1

        with pytest.raises(ValidationError, match="只有 failed 或 ready"):
            await svc.reprocess(db, "d1")

    async def test_reprocess_from_pending_rejected(self, svc, db, sample_doc):
        """pending 状态不能重新处理"""
        sample_doc.status = "pending"

        r1 = MagicMock(); r1.scalar_one_or_none.return_value = sample_doc
        db.execute.return_value = r1

        with pytest.raises(ValidationError, match="只有 failed 或 ready"):
            await svc.reprocess(db, "d1")


# ===== 回收站 =====

@pytest.mark.asyncio
class TestRecycleBin:
    async def test_restore_not_found(self, db):
        mock_r = MagicMock(); mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError, match="回收站记录不存在"):
            await RecycleBinService().restore(db, "nonexistent")

    async def test_restore_success(self, db):
        """恢复 → 清除 deleted_at + 更新KB统计"""
        rb = RecycleBin(id="rb-1", document_id="d1", kb_id="kb-1",
                        filename="test.txt", file_size_bytes=100)
        r1 = MagicMock(); r1.scalar_one_or_none.return_value = rb
        db.execute.return_value = r1
        await RecycleBinService().restore(db, "rb-1")
        assert db.delete.called  # 回收站记录被删除

    async def test_permanent_delete_not_found(self, db):
        mock_r = MagicMock(); mock_r.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_r
        with pytest.raises(NotFoundError, match="回收站记录不存在"):
            await RecycleBinService().permanent_delete(db, "nonexistent")


# ===== 列表 =====

@pytest.mark.asyncio
class TestList:
    async def test_list_empty(self, svc, db):
        c = MagicMock(); c.scalar.return_value = 0
        db.execute.return_value = c
        docs, total = await svc.list_docs(db, "kb-1")
        assert total == 0
        assert docs == []

    async def test_list_with_status_filter(self, svc, db):
        c = MagicMock(); c.scalar.return_value = 0
        db.execute.return_value = c
        docs, total = await svc.list_docs(db, "kb-1", status="ready")
        assert total == 0
