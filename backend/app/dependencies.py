"""
FastAPI 公共依赖注入。

提供各 API 端点公用的依赖函数。
"""

from typing import AsyncGenerator

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions import AuthenticationError

# ---------- 数据库 ----------

# 直接在路由中: db: AsyncSession = Depends(get_db_session)
get_db_session = get_db


# ---------- 认证 ----------

async def get_current_user(
    request: Request,
    authorization: str = Header(None),
) -> dict:
    """获取当前登录用户。

    从 JWT Token 中解析用户信息并验证。
    模块③（用户认证）开发时实现完整逻辑。

    Args:
        request: HTTP 请求
        authorization: Authorization Header

    Returns:
        当前用户信息

    Raises:
        AuthenticationError: Token 无效或过期
    """
    # 暂不强制认证，模块③补充完整逻辑
    if authorization is None:
        # 开发阶段暂不强制
        return {"id": "dev-user", "username": "dev", "role": "super_admin"}
    # TODO: 解析 JWT token，查询用户
    raise AuthenticationError("认证逻辑在模块③中实现")


async def get_current_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """要求当前用户为管理员（super_admin 或 kb_admin）。

    在模块③中实现完整的角色校验。
    """
    if current_user.get("role") not in ("super_admin", "kb_admin"):
        from app.exceptions import AuthorizationError
        raise AuthorizationError("需要管理员权限")
    return current_user
