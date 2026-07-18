"""
认证相关 Pydantic Schema。

包含登录/注册请求、Token 响应、当前用户信息等。
"""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求。

    Attributes:
        username: 用户名
        password: 密码
    """

    username: str = Field(..., min_length=1, max_length=64, description="用户名")
    password: str = Field(..., min_length=1, max_length=128, description="密码")


class TokenResponse(BaseModel):
    """Token 响应。

    Attributes:
        access_token: 访问令牌（短时效）
        refresh_token: 刷新令牌（长时效）
        token_type: 令牌类型，固定为 "bearer"
    """

    access_token: str = Field(description="访问令牌")
    refresh_token: str = Field(description="刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")


class RefreshRequest(BaseModel):
    """刷新 Token 请求。"""

    refresh_token: str = Field(..., description="刷新令牌")


class UserInfo(BaseModel):
    """当前用户信息（响应 /auth/me）。

    Attributes:
        id: 用户 ID
        username: 用户名
        email: 邮箱
        display_name: 显示名
        role: 角色
        is_active: 是否启用
    """

    id: str = Field(description="用户 ID")
    username: str = Field(description="用户名")
    email: str | None = Field(default=None, description="邮箱")
    display_name: str | None = Field(default=None, description="显示名")
    role: str = Field(description="角色")
    is_active: bool = Field(description="是否启用")
