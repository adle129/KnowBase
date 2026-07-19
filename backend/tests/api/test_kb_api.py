"""测试知识库管理 API。"""

from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient

from app.models.knowledge_base import KnowledgeBase
from app.services.auth_service import token_service


def _token(role="super_admin"):
    return token_service.create_access_token("admin-id", "admin", role)


def _sample_kb():
    return KnowledgeBase(id="kb-1", name="Test KB", description="desc", visibility="private",
                         chunk_config={}, storage_limit_mb=10240, doc_count=0,
                         total_size_bytes=0, created_by="admin-id")


@pytest.mark.asyncio
async def test_create_kb(async_client: AsyncClient):
    t = _token()
    kb = _sample_kb()
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.create", return_value=kb):
        r = await async_client.post("/api/v1/knowledge-bases", json={"name": "Test KB"},
                                    headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0


@pytest.mark.asyncio
async def test_list_kbs(async_client: AsyncClient):
    t = _token()
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.list_kbs", return_value=([], 0)):
        r = await async_client.get("/api/v1/knowledge-bases", headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0


@pytest.mark.asyncio
async def test_get_kb(async_client: AsyncClient):
    t = _token()
    kb = _sample_kb()
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_kb", return_value=kb):
        r = await async_client.get("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0


@pytest.mark.asyncio
async def test_delete_kb(async_client: AsyncClient):
    t = _token()
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.delete_kb", return_value=None):
        r = await async_client.delete("/api/v1/knowledge-bases/kb-1", headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0


@pytest.mark.asyncio
async def test_grant_query_permission(async_client: AsyncClient):
    t = _token()
    from app.models.knowledge_base import KbQueryPermission
    p = KbQueryPermission(id="p-1", kb_id="kb-1", target_type="user", target_id="u-1", granted_by="admin-id")
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.grant_query_permission", return_value=p):
        r = await async_client.post("/api/v1/knowledge-bases/kb-1/permissions/query",
                                    json={"target_type": "user", "target_id": "u-1"},
                                    headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0


@pytest.mark.asyncio
async def test_selectable_kbs(async_client: AsyncClient):
    t = _token()
    with patch("app.services.knowledge_base_service.KnowledgeBaseService.get_accessible_kb_ids", return_value=["kb-1"]):
        r = await async_client.get("/api/v1/knowledge-bases/selectable/list",
                                   headers={"Authorization": f"Bearer {t}"})
    assert r.json()["code"] == 0
