"""
认证服务。

提供 JWT Token 生成/验证、密码哈希、Token 黑名单等功能。
"""

from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


# ============================================================
# 密码哈希
# ============================================================

def hash_password(password: str) -> str:
    """对密码进行 bcrypt 哈希。

    Args:
        password: 明文密码

    Returns:
        bcrypt 哈希字符串
    """
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """验证密码与哈希是否匹配。

    Args:
        password: 明文密码
        password_hash: bcrypt 哈希

    Returns:
        是否匹配
    """
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


# ============================================================
# JWT Token 服务
# ============================================================

class TokenService:
    """JWT Token 签发与验证。

    使用 HS256 算法，Access Token 短时效、Refresh Token 长时效。
    Refresh Token 可被主动吊销（存入 Redis 黑名单）。
    """

    def __init__(self):
        self.secret = settings.JWT_SECRET_KEY
        self.algorithm = settings.JWT_ALGORITHM
        self.access_expire = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        self.refresh_expire = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS

    def create_access_token(self, user_id: str, username: str, role: str) -> str:
        """签发 Access Token。

        Args:
            user_id: 用户 ID
            username: 用户名
            role: 角色

        Returns:
            JWT Access Token 字符串
        """
        payload = {
            "sub": user_id,
            "username": username,
            "role": role,
            "type": "access",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=self.access_expire),
        }
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def create_refresh_token(self, user_id: str) -> str:
        """签发 Refresh Token。

        Args:
            user_id: 用户 ID

        Returns:
            JWT Refresh Token 字符串
        """
        payload = {
            "sub": user_id,
            "type": "refresh",
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc)
            + timedelta(days=self.refresh_expire),
        }
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def decode_token(self, token: str) -> dict:
        """解码并验证 JWT Token。

        Args:
            token: JWT Token 字符串

        Returns:
            Token payload 字典

        Raises:
            JWTError: Token 无效或过期
        """
        return jwt.decode(token, self.secret, algorithms=[self.algorithm])

    def create_tokens(
        self, user_id: str, username: str, role: str
    ) -> tuple[str, str]:
        """一次性签发 Access + Refresh Token。

        Args:
            user_id: 用户 ID
            username: 用户名
            role: 角色

        Returns:
            (access_token, refresh_token)
        """
        access = self.create_access_token(user_id, username, role)
        refresh = self.create_refresh_token(user_id)
        return access, refresh


# 全局 Token 服务实例
token_service = TokenService()


# ============================================================
# 认证业务逻辑
# ============================================================

async def authenticate_user(db: AsyncSession, username: str, password: str) -> User | None:
    """验证用户名和密码，返回用户对象或 None。

    Args:
        db: 数据库会话
        username: 用户名
        password: 明文密码

    Returns:
        User 对象，或 None（认证失败）
    """
    stmt = select(User).where(User.username == username)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        return None
    if not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None

    return user


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    """按 ID 查询用户。

    Args:
        db: 数据库会话
        user_id: 用户 ID

    Returns:
        User 对象或 None
    """
    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
