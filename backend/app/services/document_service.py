"""
文档管理服务。
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import NotFoundError, ValidationError
from app.models.document import Document, DocumentChunk, RecycleBin
from app.services.file_service import process_file_content, validate_file


class DocumentService:
    """文档服务。"""

    async def upload(
        self, db: AsyncSession, kb_id: str, filename: str, file_type: str,
        file_data: bytes, uploaded_by: str,
    ) -> Document:
        # 校验
        err = validate_file(filename, len(file_data))
        if err:
            raise ValidationError(err)

        # 检查知识库存储限额
        from app.models.knowledge_base import KnowledgeBase
        r = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
        kb = r.scalar_one_or_none()
        if not kb:
            raise NotFoundError(f"知识库不存在: {kb_id}")
        if kb.total_size_bytes + len(file_data) > kb.storage_limit_mb * 1024 * 1024:
            raise ValidationError(f"知识库 {kb.name} 存储空间不足")

        # 检查平台总存储
        r = await db.execute(select(func.sum(Document.file_size_bytes)))
        platform_total = r.scalar() or 0
        limit = settings.MAX_PLATFORM_STORAGE_GB * 1024 * 1024 * 1024
        if platform_total + len(file_data) > limit:
            raise ValidationError("平台总存储空间不足")

        # 处理文件
        storage_path, extracted_text = await process_file_content(
            file_data, filename, file_type
        )

        # 创建文档记录 (status=pending)
        import hashlib
        doc = Document(
            kb_id=kb_id, filename=filename, file_type=file_type,
            file_size_bytes=len(file_data),
            file_hash=hashlib.sha256(file_data).hexdigest(),
            storage_path=storage_path, status="pending",
            uploaded_by=uploaded_by,
        )
        db.add(doc)
        await db.flush()
        await db.refresh(doc)

        # 更新知识库统计
        await db.execute(
            update(KnowledgeBase).where(KnowledgeBase.id == kb_id).values(
                total_size_bytes=KnowledgeBase.total_size_bytes + len(file_data),
                doc_count=KnowledgeBase.doc_count + 1,
            )
        )

        # TODO: 触发 Celery 异步处理 (分块→向量化)
        # 模块⑦实现: process_document.delay(str(doc.id))

        return doc

    async def list_docs(
        self, db: AsyncSession, kb_id: str, page: int = 1, page_size: int = 20,
        status: str | None = None,
    ) -> tuple[list[Document], int]:
        stmt = select(Document).where(Document.kb_id == kb_id, Document.deleted_at == None)
        cnt = select(func.count(Document.id)).where(
            Document.kb_id == kb_id, Document.deleted_at == None
        )
        if status:
            stmt = stmt.where(Document.status == status)
            cnt = cnt.where(Document.status == status)
        r = await db.execute(cnt)
        total = r.scalar() or 0
        offset = (page - 1) * page_size
        stmt = stmt.order_by(Document.created_at.desc()).offset(offset).limit(page_size)
        r = await db.execute(stmt)
        return list(r.scalars().all()), total

    async def get_doc(self, db: AsyncSession, doc_id: str) -> Document:
        r = await db.execute(
            select(Document).where(Document.id == doc_id, Document.deleted_at == None)
        )
        doc = r.scalar_one_or_none()
        if not doc:
            raise NotFoundError(f"文档不存在: {doc_id}")
        return doc

    async def delete_doc(self, db: AsyncSession, doc_id: str, deleted_by: str) -> None:
        doc = await self.get_doc(db, doc_id)
        # 软删除
        doc.deleted_at = datetime.now(timezone.utc)
        # 移入回收站
        rb = RecycleBin(
            document_id=doc.id, kb_id=doc.kb_id, filename=doc.filename,
            file_size_bytes=doc.file_size_bytes, deleted_by=deleted_by,
            deleted_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.RECYCLE_RETENTION_DAYS),
        )
        db.add(rb)
        # 更新知识库统计
        from app.models.knowledge_base import KnowledgeBase
        await db.execute(
            update(KnowledgeBase).where(KnowledgeBase.id == doc.kb_id).values(
                total_size_bytes=KnowledgeBase.total_size_bytes - doc.file_size_bytes,
                doc_count=func.greatest(KnowledgeBase.doc_count - 1, 0),
            )
        )
        await db.flush()

    async def reprocess(self, db: AsyncSession, doc_id: str) -> Document:
        doc = await self.get_doc(db, doc_id)
        if doc.status not in ("failed", "ready"):
            raise ValidationError(f"只有 failed 或 ready 状态的文档可重新处理，当前: {doc.status}")
        doc.status = "pending"
        doc.retry_count = 0
        doc.fail_reason = None
        await db.flush()
        await db.refresh(doc)
        # TODO: 触发 Celery 重新处理
        return doc


class RecycleBinService:
    """回收站服务。"""

    async def list_items(
        self, db: AsyncSession, page: int = 1, page_size: int = 20,
    ) -> tuple[list[RecycleBin], int]:
        r = await db.execute(select(func.count(RecycleBin.id)))
        total = r.scalar() or 0
        offset = (page - 1) * page_size
        r = await db.execute(
            select(RecycleBin).order_by(RecycleBin.deleted_at.desc()).offset(offset).limit(page_size)
        )
        return list(r.scalars().all()), total

    async def restore(self, db: AsyncSession, item_id: str) -> None:
        r = await db.execute(select(RecycleBin).where(RecycleBin.id == item_id))
        rb = r.scalar_one_or_none()
        if not rb:
            raise NotFoundError(f"回收站记录不存在: {item_id}")
        # 恢复文档
        await db.execute(
            update(Document).where(Document.id == rb.document_id).values(deleted_at=None)
        )
        # 更新知识库统计
        from app.models.knowledge_base import KnowledgeBase
        await db.execute(
            update(KnowledgeBase).where(KnowledgeBase.id == rb.kb_id).values(
                total_size_bytes=KnowledgeBase.total_size_bytes + (rb.file_size_bytes or 0),
                doc_count=KnowledgeBase.doc_count + 1,
            )
        )
        # 删除回收站记录
        await db.delete(rb)
        await db.flush()

    async def permanent_delete(self, db: AsyncSession, item_id: str) -> None:
        r = await db.execute(select(RecycleBin).where(RecycleBin.id == item_id))
        rb = r.scalar_one_or_none()
        if not rb:
            raise NotFoundError(f"回收站记录不存在: {item_id}")
        # 删除 MinIO 文件（异步忽略错误）
        from app.connectors.storage import storage_client
        try:
            r2 = await db.execute(select(Document.storage_path).where(Document.id == rb.document_id))
            path = r2.scalar_one_or_none()
            if path:
                await storage_client.delete(path)
        except Exception:
            pass
        # 删除回收站记录
        await db.delete(rb)
        await db.flush()


doc_service = DocumentService()
rb_service = RecycleBinService()
