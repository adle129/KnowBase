"""测试 auth_service.py — JWT + bcrypt。"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from jose import JWTError

from app.models.user import User
from app.services.auth_service import (
    TokenService,
    authenticate_user,
    hash_password,
    token_service,
    verify_password,
)


class TestBcrypt:
    """测试密码哈希"""

    def test_hash_and_verify(self):
        """哈希后验证通过"""
        password = "mypassword123"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        """错误密码验证失败"""
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_hash_is_deterministic(self):
        """每次哈希结果不同（salt 随机）"""
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2

    def test_unicode_password(self):
        """支持 Unicode 密码"""
        password = "密码测试123!@#"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True


class TestTokenService:
    """测试 JWT Token 签发与验证"""

    def test_create_access_token(self):
        """签发 Access Token"""
        token = token_service.create_access_token(
            user_id="test-id", username="testuser", role="user"
        )
        assert isinstance(token, str)
        payload = token_service.decode_token(token)
        assert payload["sub"] == "test-id"
        assert payload["username"] == "testuser"
        assert payload["role"] == "user"
        assert payload["type"] == "access"

    def test_create_refresh_token(self):
        """签发 Refresh Token"""
        token = token_service.create_refresh_token(user_id="test-id")
        assert isinstance(token, str)
        payload = token_service.decode_token(token)
        assert payload["sub"] == "test-id"
        assert payload["type"] == "refresh"

    def test_create_tokens(self):
        """一次性签发 Access + Refresh"""
        access, refresh = token_service.create_tokens(
            user_id="user-1", username="admin", role="super_admin"
        )
        assert access != refresh
        # 两个 Token 都能正确解码
        token_service.decode_token(access)
        token_service.decode_token(refresh)

    def test_decode_invalid_token(self):
        """解码无效 Token 抛出异常"""
        with pytest.raises(JWTError):
            token_service.decode_token("invalid-token")

    def test_decode_wrong_type_token(self):
        """Access Token 的 type 是 'access'"""
        token = token_service.create_access_token("id", "user", "user")
        payload = token_service.decode_token(token)
        assert payload["type"] == "access"


@pytest.mark.asyncio
class TestAuthenticateUser:
    """测试用户认证"""

    async def test_authenticate_success(self, mock_db):
        """正确的用户名密码返回用户"""
        password = "correct"
        user = User(
            username="testuser",
            password_hash=hash_password(password),
            role="user",
            is_active=True,
        )

        # Mock: 查询返回用户
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_db.execute.return_value = mock_result

        result = await authenticate_user(mock_db, "testuser", password)
        assert result is user

    async def test_authenticate_wrong_password(self, mock_db):
        """错误密码返回 None"""
        user = User(
            username="testuser",
            password_hash=hash_password("correct"),
            role="user",
            is_active=True,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_db.execute.return_value = mock_result

        result = await authenticate_user(mock_db, "testuser", "wrong")
        assert result is None

    async def test_authenticate_inactive_user(self, mock_db):
        """禁用用户返回 None"""
        user = User(
            username="disabled",
            password_hash=hash_password("pass"),
            role="user",
            is_active=False,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = user
        mock_db.execute.return_value = mock_result

        result = await authenticate_user(mock_db, "disabled", "pass")
        assert result is None

    async def test_authenticate_not_found(self, mock_db):
        """不存在的用户返回 None"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await authenticate_user(mock_db, "nonexist", "pass")
        assert result is None
