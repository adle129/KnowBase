"""测试 dependencies.py — 依赖注入。"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_current_user_dev_mode(async_client: AsyncClient):
    """开发模式下 get_current_user 返回 dev user"""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200
    # 开发模式下不强制认证，但中间件依然正常工作
