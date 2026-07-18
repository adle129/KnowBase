"""
FastAPI 公共依赖注入。

提供各 API 端点公用的依赖函数。
"""

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import AuthenticationError, AuthorizationError


# ---------- 数据库 ----------

get_db_session = get_db


# ---------- 认证 ----------

async def get_current_user(request: Request) -> dict:
    """获取当前登录用户。

    从 JWT 中间件注入的 request.state.current_user 中读取用户信息。
    如果未认证则抛出 AuthenticationError。

    Args:
        request: HTTP 请求（JWT 中间件已解析 Token 并注入 current_user）

    Returns:
        {"sub": user_id, "username": "...", "role": "..."}

    Raises:
        AuthenticationError: 未登录或 Token 无效
    """
    user = getattr(request.state, "current_user", None)
    if user is None:
        raise AuthenticationError("请先登录")
    return user


async def get_current_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """要求当前用户为管理员（super_admin 或 kb_admin）。

    Args:
        current_user: 当前用户信息

    Returns:
        当前管理员信息

    Raises:
        AuthorizationError: 角色不是管理员
    """
    if current_user.get("role") not in ("super_admin", "kb_admin"):
        raise AuthorizationError("需要管理员权限")
    return current_user
