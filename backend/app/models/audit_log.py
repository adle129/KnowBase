"""
审计日志模型。

记录系统中所有敏感操作的完整审计追踪。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, utcnow


class AuditLog(Base, UUIDPrimaryKeyMixin):
    """审计日志。

    Attributes:
        action: 操作类型 — kb_create|kb_delete|doc_upload|permission_grant|user_create|...
        operator_id: 操作人 ID
        operator_ip: 操作人 IP
        target_type: 操作目标类型 — kb|document|user|group|permission
        target_id: 操作目标 ID
        detail: 操作详情（JSONB）
    """

    __tablename__ = "audit_logs"

    action: Mapped[str] = mapped_column(String(64), nullable=False)
    operator_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )
    operator_ip: Mapped[str | None] = mapped_column(String(45))  # IPv6 max 45 chars
    target_type: Mapped[str | None] = mapped_column(String(32))
    target_id: Mapped[str | None] = mapped_column(UUID(as_uuid=False))
    detail: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    def __repr__(self) -> str:
        return f"<AuditLog {self.action}>"
