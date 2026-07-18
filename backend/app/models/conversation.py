"""
对话与消息模型。

- Conversation: 一次对话会话（关联用户、模型、知识库）
- Message: 单条消息（user/assistant/system）
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ARRAY, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class Conversation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """对话。

    Attributes:
        user_id: 用户 ID
        title: 对话标题（默认"新对话"，可重命名）
        model_id: 使用的 LLM 模型 ID
        kb_ids: 关联的知识库 ID 列表（空即为纯模型对话）
        message_count: 消息数量
    """

    __tablename__ = "conversations"

    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(512), default="新对话")
    model_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("model_configs.id")
    )
    kb_ids: Mapped[list[str] | None] = mapped_column(
        ARRAY(UUID(as_uuid=False)), default=list, server_default="{}"
    )
    message_count: Mapped[int] = mapped_column(Integer, default=0)

    def __repr__(self) -> str:
        return f"<Conversation {self.title[:30]}>"


class Message(Base, UUIDPrimaryKeyMixin):
    """消息。

    Attributes:
        conversation_id: 所属对话
        role: 角色 — user | assistant | system
        content: 消息内容（Markdown 格式）
        sources: 引用来源 — [{doc_name, kb_name, chunk_text, score, doc_id}]
        model_id: 生成此消息的模型
        token_count: Token 消耗
        feedback: 用户反馈 — like | dislike | null
    """

    __tablename__ = "messages"

    conversation_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[list[dict] | None] = mapped_column(JSONB, default=list)
    model_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("model_configs.id")
    )
    token_count: Mapped[int | None] = mapped_column(Integer)
    feedback: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    def __repr__(self) -> str:
        return f"<Message role={self.role} conv={self.conversation_id[:8]}>"
