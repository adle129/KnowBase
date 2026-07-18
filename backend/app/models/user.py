"""
用户与用户组模型。

- User: 系统用户
- UserGroup: 用户组（批量授权）
- UserGroupMember: 用户 ↔ 用户组关联
"""

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """系统用户。

    Attributes:
        username: 用户名（唯一）
        password_hash: bcrypt 密码哈希
        email: 邮箱
        display_name: 显示名
        role: 角色 — super_admin | kb_admin | user
        is_active: 是否启用
    """

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    email: Mapped[str | None] = mapped_column(String(128))
    display_name: Mapped[str | None] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(
        String(16), nullable=False, default="user", server_default="user"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )

    # 关联
    group_memberships: Mapped[list["UserGroupMember"]] = relationship(
        back_populates="user", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<User {self.username} role={self.role}>"


class UserGroup(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """用户组。

    用于批量授权管理。用户最终权限 = 个人权限 ∪ 所属组权限。

    Attributes:
        name: 组名（唯一）
        description: 描述
        created_by: 创建者 ID
    """

    __tablename__ = "user_groups"

    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )

    # 关联
    members: Mapped[list["UserGroupMember"]] = relationship(
        back_populates="group", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<UserGroup {self.name}>"


class UserGroupMember(Base, UUIDPrimaryKeyMixin):
    """用户组-成员关联（多对多中间表）。

    Attributes:
        user_id: 用户 ID
        group_id: 用户组 ID
    """

    __tablename__ = "user_group_members"

    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("user_groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    # 关联
    user: Mapped["User"] = relationship(back_populates="group_memberships")
    group: Mapped["UserGroup"] = relationship(back_populates="members")

    __table_args__ = (
        UniqueConstraint("user_id", "group_id", name="uq_user_group_member"),
    )
