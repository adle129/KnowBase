"""测试认证 API — /auth/login, /auth/me, /auth/refresh, /auth/logout。"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.user import User
from app.services.auth_service import hash_password, token_service


@pytest.mark.asyncio
async def test_login_success(async_client: AsyncClient):
    """登录成功返回 Token"""
    password = "testpass"
    user = User(
        id="test-user-id",
        username="testuser",
        password_hash=hash_password(password),
        role="user",
        is_active=True,
    )

    with patch(
        "app.services.auth_service.select", autospec=True
    ), patch.object(
        type(user), "username", "testuser"
    ):
        # 直接 mock authenticate_user 函数
        with patch(
            "app.api.v1.auth.authenticate_user", return_value=user
        ):
            response = await async_client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "testpass"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert len(data["data"]["access_token"]) > 0
        assert len(data["data"]["refresh_token"]) > 0
        assert data["data"]["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_credentials(async_client: AsyncClient):
    """错误密码返回 4001"""
    with patch("app.api.v1.auth.authenticate_user", return_value=None):
        response = await async_client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "wrong"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 4001


@pytest.mark.asyncio
async def test_me_unauthorized(async_client: AsyncClient):
    """未登录访问 /auth/me 返回认证错误"""
    response = await async_client.get("/api/v1/auth/me")
    data = response.json()
    assert data["code"] == 4001


@pytest.mark.asyncio
async def test_me_with_token(async_client: AsyncClient):
    """使用有效 Token 访问 /auth/me 成功"""
    user_id = "test-user-id"
    token = token_service.create_access_token(user_id, "testuser", "user")

    user = User(
        id=user_id,
        username="testuser",
        email="test@test.com",
        display_name="Test",
        role="user",
        is_active=True,
    )

    with patch(
        "app.services.auth_service.get_user_by_id", return_value=user
    ):
        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert data["data"]["username"] == "testuser"
    assert data["data"]["role"] == "user"


@pytest.mark.asyncio
async def test_refresh_token(async_client: AsyncClient):
    """刷新 Token — 使用有效 Refresh Token"""
    refresh = token_service.create_refresh_token("user-id")

    response = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert len(data["data"]["access_token"]) > 0
    assert len(data["data"]["refresh_token"]) > 0


@pytest.mark.asyncio
async def test_refresh_invalid_token(async_client: AsyncClient):
    """无效 Refresh Token 返回 4001"""
    response = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid-token"},
    )

    data = response.json()
    assert data["code"] == 4001


@pytest.mark.asyncio
async def test_logout(async_client: AsyncClient):
    """登出成功"""
    token = token_service.create_access_token("user-id", "testuser", "user")

    response = await async_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )

    data = response.json()
    assert data["code"] == 0
    assert data["message"] == "登出成功"
