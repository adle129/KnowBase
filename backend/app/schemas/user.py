"""
用户管理 Pydantic Schema。
"""

from pydantic import BaseModel, Field


class UserCreateRequest(BaseModel):
    """创建用户请求。"""

    username: str = Field(..., min_length=1, max_length=64, description="用户名")
    password: str = Field(..., min_length=6, max_length=128, description="密码")
    email: str | None = Field(default=None, max_length=128, description="邮箱")
    display_name: str | None = Field(default=None, max_length=128, description="显示名")
    role: str = Field(default="user", pattern=r"^(super_admin|kb_admin|user)$", description="角色")


class UserUpdateRequest(BaseModel):
    """更新用户请求。"""

    email: str | None = Field(default=None, max_length=128, description="邮箱")
    display_name: str | None = Field(default=None, max_length=128, description="显示名")
    role: str | None = Field(default=None, pattern=r"^(super_admin|kb_admin|user)$", description="角色")
    is_active: bool | None = Field(default=None, description="是否启用")


class PasswordResetRequest(BaseModel):
    """重置密码请求。"""

    new_password: str = Field(..., min_length=6, max_length=128, description="新密码")


class UserResponse(BaseModel):
    """用户列表/详情响应。"""

    model_config = {"from_attributes": True}

    id: str
    username: str
    email: str | None = None
    display_name: str | None = None
    role: str
    is_active: bool
    created_at: str | None = None
    updated_at: str | None = None
