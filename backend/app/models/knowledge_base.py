"""
知识库与权限模型。

- KnowledgeBase: 知识库
- KbQueryPermission: 查询权限（谁可以检索该知识库）
- KbManagePermission: 管理权限（谁可以上传/删除/配置该知识库）

权限并集规则：
  用户最终权限 = 个人直接权限 ∪ 所属用户组的权限
  查询权限和管理权限独立授予。
"""

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class KnowledgeBase(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """知识库。

    每个知识库可设置为公开（全体可查）或私有（仅授权用户/组可查）。

    Attributes:
        name: 知识库名称
        description: 描述
        visibility: 可见性 — public | private
        chunk_config: 知识库级分块配置覆盖（JSONB）
        storage_limit_mb: 存储上限（MB），默认 10240
        doc_count: 文档数量
        total_size_bytes: 已用存储（字节）
        created_by: 创建者 ID
    """

    __tablename__ = "knowledge_bases"

    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(
        String(16), nullable=False, default="private", server_default="private"
    )
    chunk_config: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    storage_limit_mb: Mapped[int] = mapped_column(
        BigInteger, default=10240
    )
    doc_count: Mapped[int] = mapped_column(Integer, default=0)
    total_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    created_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )

    def __repr__(self) -> str:
        return f"<KnowledgeBase {self.name}>"


class KbQueryPermission(Base, UUIDPrimaryKeyMixin):
    """知识库查询权限。

    授权某用户或某用户组可以在对话中检索该知识库。

    Attributes:
        kb_id: 知识库 ID
        target_type: 授权目标类型 — user | group
        target_id: 目标 ID（user_id 或 group_id）
        granted_by: 授权人 ID
    """

    __tablename__ = "kb_query_permissions"

    kb_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    granted_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    __table_args__ = (
        UniqueConstraint(
            "kb_id", "target_type", "target_id", name="uq_kb_query_perm"
        ),
    )


class KbManagePermission(Base, UUIDPrimaryKeyMixin):
    """知识库管理权限。

    授权某用户或某用户组可以管理该知识库（上传/删除/配置）。

    Attributes:
        kb_id: 知识库 ID
        target_type: 授权目标类型 — user | group
        target_id: 目标 ID（user_id 或 group_id）
        granted_by: 授权人 ID
    """

    __tablename__ = "kb_manage_permissions"

    kb_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    granted_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    __table_args__ = (
        UniqueConstraint(
            "kb_id", "target_type", "target_id", name="uq_kb_manage_perm"
        ),
    )
