"""测试认证 API — 覆盖全部返回值+message+字段完整性。"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.user import User
from app.services.auth_service import hash_password, token_service


# ==================================================================
# POST /auth/login
# ==================================================================

@pytest.mark.asyncio
class TestLogin:
    async def test_success(self, async_client: AsyncClient):
        """登录成功 → code=0, message=success, 返回完整Token+字段"""
        user = User(id="u1", username="testuser",
                    password_hash=hash_password("pass"), role="user", is_active=True)
        with patch("app.api.v1.auth.authenticate_user", return_value=user):
            r = await async_client.post("/api/v1/auth/login",
                                         json={"username":"testuser","password":"pass"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert len(d["data"]["access_token"]) > 0
        assert len(d["data"]["refresh_token"]) > 0
        assert d["data"]["token_type"] == "bearer"

    async def test_wrong_password(self, async_client: AsyncClient):
        """密码错误 → code=4001, 明确message"""
        with patch("app.api.v1.auth.authenticate_user", return_value=None):
            r = await async_client.post("/api/v1/auth/login",
                                         json={"username":"testuser","password":"wrong"})
        d = r.json()
        assert d["code"] == 4001
        assert d["message"] == "用户名或密码错误"
        assert d["data"] is None

    async def test_user_not_found(self, async_client: AsyncClient):
        """用户不存在 → code=4001, 与密码错误相同message(防枚举)"""
        with patch("app.api.v1.auth.authenticate_user", return_value=None):
            r = await async_client.post("/api/v1/auth/login",
                                         json={"username":"nobody","password":"pass"})
        d = r.json()
        assert d["code"] == 4001
        assert d["message"] == "用户名或密码错误"

    async def test_user_disabled(self, async_client: AsyncClient):
        """账号被禁用 → code=4001 (authenticate_user返回None)"
        当前实现将所有认证失败统一返回4001，message一致"""
        with patch("app.api.v1.auth.authenticate_user", return_value=None):
            r = await async_client.post("/api/v1/auth/login",
                                         json={"username":"disabled","password":"pass"})
        d = r.json()
        assert d["code"] == 4001
        assert d["message"] == "用户名或密码错误"

    async def test_empty_username(self, async_client: AsyncClient):
        """空用户名 → Pydantic校验失败 422"""
        r = await async_client.post("/api/v1/auth/login",
                                     json={"username":"","password":"pass"})
        assert r.status_code == 422

    async def test_missing_password(self, async_client: AsyncClient):
        """缺少密码字段 → Pydantic校验失败 422"""
        r = await async_client.post("/api/v1/auth/login",
                                     json={"username":"test"})
        assert r.status_code == 422


# ==================================================================
# POST /auth/refresh
# ==================================================================

@pytest.mark.asyncio
class TestRefresh:
    async def test_success(self, async_client: AsyncClient):
        """有效Refresh Token → code=0, 新Token对"""
        t = token_service.create_refresh_token("u1")
        r = await async_client.post("/api/v1/auth/refresh", json={"refresh_token": t})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert len(d["data"]["access_token"]) > 0
        assert len(d["data"]["refresh_token"]) > 0
        assert d["data"]["token_type"] == "bearer"

    async def test_invalid_token(self, async_client: AsyncClient):
        """无效Token → code=4001, 明确message"""
        r = await async_client.post("/api/v1/auth/refresh",
                                     json={"refresh_token":"garbage"})
        d = r.json()
        assert d["code"] == 4001
        assert d["message"] == "Token 无效或已过期"

    async def test_wrong_token_type(self, async_client: AsyncClient):
        """用Access Token当Refresh → code=4001, 明确message说明类型错误"""
        access = token_service.create_access_token("u1", "user", "user")
        r = await async_client.post("/api/v1/auth/refresh",
                                     json={"refresh_token": access})
        d = r.json()
        assert d["code"] == 4001
        assert "类型" in d["message"]

    async def test_expired_token(self, async_client: AsyncClient):
        """过期Token → code=4001"""
        # 手动构造已过期的 token（exp 设为过去）
        from datetime import datetime, timedelta, timezone
        from jose import jwt
        from app.config import settings
        payload = {
            "sub": "u1", "type": "refresh",
            "iat": datetime.now(timezone.utc) - timedelta(days=10),
            "exp": datetime.now(timezone.utc) - timedelta(days=1),
        }
        expired = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")
        r = await async_client.post("/api/v1/auth/refresh",
                                     json={"refresh_token": expired})
        assert r.json()["code"] == 4001


# ==================================================================
# POST /auth/logout
# ==================================================================

@pytest.mark.asyncio
class TestLogout:
    async def test_success(self, async_client: AsyncClient):
        """登出成功 → code=0, message='登出成功'"""
        t = token_service.create_access_token("u1", "user", "user")
        r = await async_client.post("/api/v1/auth/logout",
                                     headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "登出成功"

    async def test_without_token(self, async_client: AsyncClient):
        """未登录登出 → 401"""
        r = await async_client.post("/api/v1/auth/logout")
        d = r.json()
        assert d["code"] == 4001
        assert "登录" in d["message"]


# ==================================================================
# GET /auth/me
# ==================================================================

@pytest.mark.asyncio
class TestMe:
    async def test_success_all_fields(self, async_client: AsyncClient):
        """有效Token → code=0, 返回全部6个字段"""
        uid = "test-user-id"
        t = token_service.create_access_token(uid, "testuser", "user")
        user = User(id=uid, username="testuser", email="test@test.com",
                    display_name="Test User", role="user", is_active=True)
        with patch("app.services.auth_service.get_user_by_id", return_value=user):
            r = await async_client.get("/api/v1/auth/me",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert d["data"]["id"] == uid
        assert d["data"]["username"] == "testuser"
        assert d["data"]["email"] == "test@test.com"
        assert d["data"]["display_name"] == "Test User"
        assert d["data"]["role"] == "user"
        assert d["data"]["is_active"] is True

    async def test_user_without_email(self, async_client: AsyncClient):
        """用户无email/display_name → 返回null"""
        uid = "u2"
        t = token_service.create_access_token(uid, "minimal", "user")
        user = User(id=uid, username="minimal", email=None, display_name=None,
                    role="user", is_active=True)
        with patch("app.services.auth_service.get_user_by_id", return_value=user):
            r = await async_client.get("/api/v1/auth/me",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()["data"]
        assert d["email"] is None
        assert d["display_name"] is None

    async def test_unauthorized(self, async_client: AsyncClient):
        """未登录 → 401"""
        r = await async_client.get("/api/v1/auth/me")
        d = r.json()
        assert d["code"] == 4001
        assert "登录" in d["message"]

    async def test_user_deleted(self, async_client: AsyncClient):
        """用户已删除 → 4001, 明确message"""
        uid = "deleted-user"
        t = token_service.create_access_token(uid, "deleted", "user")
        with patch("app.services.auth_service.get_user_by_id", return_value=None):
            r = await async_client.get("/api/v1/auth/me",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4001
        assert d["message"] == "用户不存在或已被删除"
