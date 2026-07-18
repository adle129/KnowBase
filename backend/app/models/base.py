"""
SQLAlchemy 基础模型。

提供所有模型的公共字段和工具混入类。
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    """返回当前 UTC 时间（带时区）。"""
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    """生成 UUID4 字符串。"""
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""
    pass


class TimestampMixin:
    """时间戳混入类 — 自动记录创建和更新时间。

    用法:
        class MyModel(Base, TimestampMixin):
            ...
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class UUIDPrimaryKeyMixin:
    """UUID 主键混入类。

    用法:
        class MyModel(Base, UUIDPrimaryKeyMixin):
            ...
    """

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=new_uuid
    )


class SoftDeleteMixin:
    """软删除混入类。

    通过 deleted_at 字段标记删除状态，不实际删除记录。

    用法:
        class MyModel(Base, SoftDeleteMixin):
            ...
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    @property
    def is_deleted(self) -> bool:
        """是否已被软删除。"""
        return self.deleted_at is not None
