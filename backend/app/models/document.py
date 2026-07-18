"""
文档与回收站模型。

- Document: 上传的文档（支持 PDF/Word/Excel/PPT/TXT/图片）
- DocumentChunk: 文档分块记录（关联 Milvus 向量 ID）
- RecycleBin: 回收站（软删除文档 30 天保留）
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utcnow,
)


class Document(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """文档。

    记录上传文件的元信息和处理状态。
    状态机: pending → processing → ready | failed

    Attributes:
        kb_id: 所属知识库
        filename: 原始文件名
        file_type: 文件类型 — pdf|docx|xlsx|pptx|txt|png|jpg|jpeg
        file_size_bytes: 文件大小
        file_hash: SHA-256（用于去重/覆盖判断）
        language: 检测到的文档语言 — zh|en|mixed
        chunk_count: 分块数量
        storage_path: MinIO 对象 key
        status: 处理状态 — pending|processing|ready|failed
        fail_reason: 失败原因
        retry_count: 重试次数
        processed_at: 处理完成时间
        uploaded_by: 上传者
    """

    __tablename__ = "documents"

    kb_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64))
    language: Mapped[str | None] = mapped_column(String(8))
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    fail_reason: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    uploaded_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )

    def __repr__(self) -> str:
        return f"<Document {self.filename} status={self.status}>"


class DocumentChunk(Base, UUIDPrimaryKeyMixin):
    """文档分块记录。

    每个 chunk 对应 Milvus 中的一条向量数据。

    Attributes:
        document_id: 所属文档
        chunk_index: 分块序号（从 0 开始）
        chunk_text: 分块原始文本
        vector_id: Milvus 中对应向量 ID
        char_count: 字符数
        language: 分块语言
        metadata: 额外元数据（关键词等）
    """

    __tablename__ = "document_chunks"

    document_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    vector_id: Mapped[str | None] = mapped_column(String(256))
    char_count: Mapped[int | None] = mapped_column(Integer)
    language: Mapped[str | None] = mapped_column(String(8))
    extra_metadata: Mapped[dict | None] = mapped_column(
        "metadata", JSONB, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]


class RecycleBin(Base, UUIDPrimaryKeyMixin):
    """回收站。

    默认保留 30 天后自动清理。

    Attributes:
        document_id: 原文档 ID
        kb_id: 原所属知识库
        filename: 文件名
        file_size_bytes: 文件大小
        deleted_by: 删除操作人
        deleted_at: 删除时间
        expires_at: 过期时间（30 天后自动清理）
    """

    __tablename__ = "recycle_bin"

    document_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    kb_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    filename: Mapped[str | None] = mapped_column(String(512))
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    deleted_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
