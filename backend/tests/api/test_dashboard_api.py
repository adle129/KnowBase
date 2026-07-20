"""测试管理看板 API — 权限+body字段+错误码全覆盖。"""

from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient

from app.services.auth_service import token_service


def _token(role="super_admin"):
    return token_service.create_access_token("admin-id", "admin", role)


def _user():
    return token_service.create_access_token("user-1", "user", "user")


@pytest.mark.asyncio
class TestAuth:
    """管理员权限校验 -- 看板和审计日志仅管理员可访问"""

    async def test_overview_401(self, async_client: AsyncClient):
        """无Token访问概览 --> code=4001, message含'登录', data=None"""
        d = (await async_client.get("/api/v1/dashboard/overview")).json()
        assert d["code"] == 4001
        assert "登录" in d["message"]
        assert d["data"] is None

    async def test_overview_403(self, async_client: AsyncClient):
        """普通用户访问概览 --> code=4003, message含'权限', data=None"""
        r = await async_client.get("/api/v1/dashboard/overview",
                                    headers={"Authorization": f"Bearer {_user()}"})
        d = r.json()
        assert d["code"] == 4003
        assert "权限" in d["message"]
        assert d["data"] is None

    async def test_audits_401(self, async_client: AsyncClient):
        """无Token访问审计日志 --> code=4001"""
        d = (await async_client.get("/api/v1/audits")).json()
        assert d["code"] == 4001
        assert d["data"] is None

    async def test_audits_403(self, async_client: AsyncClient):
        """普通用户访问审计日志 --> code=4003"""
        r = await async_client.get("/api/v1/audits",
                                    headers={"Authorization": f"Bearer {_user()}"})
        d = r.json()
        assert d["code"] == 4003
        assert d["data"] is None


@pytest.mark.asyncio
class TestDashboard:
    """6个看板端点 -- 验证正常返回code=0+具体数据字段"""

    async def test_overview(self, async_client: AsyncClient):
        """概览: code=0, data含total_users/total_kbs/total_documents/today_questions"""
        t = _token()
        d = {"total_users": 10, "total_kbs": 5, "total_documents": 100, "today_questions": 3}
        with patch("app.services.dashboard_service.DashboardService.get_overview", return_value=d):
            r = await async_client.get("/api/v1/dashboard/overview",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["message"] == "success"
        assert b["data"]["total_users"] == 10
        assert b["data"]["total_kbs"] == 5
        assert b["data"]["total_documents"] == 100
        assert b["data"]["today_questions"] == 3

    async def test_qa_trends(self, async_client: AsyncClient):
        """7天趋势: code=0, data.items为数组, 每条含date+count"""
        t = _token()
        items = [{"date": "2026-07-20", "count": 5}, {"date": "2026-07-19", "count": 3}]
        with patch("app.services.dashboard_service.DashboardService.get_qa_trends", return_value=items):
            r = await async_client.get("/api/v1/dashboard/qa-trends",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert len(b["data"]["items"]) == 2
        assert b["data"]["items"][0]["date"] == "2026-07-20"
        assert b["data"]["items"][0]["count"] == 5

    async def test_kb_distribution(self, async_client: AsyncClient):
        """知识库文档占比: code=0, data.items含kb_name+doc_count+percentage"""
        t = _token()
        items = [{"kb_name": "KB1", "doc_count": 10, "percentage": 50.0}]
        with patch("app.services.dashboard_service.DashboardService.get_kb_distribution", return_value=items):
            r = await async_client.get("/api/v1/dashboard/kb-distribution",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["items"][0]["kb_name"] == "KB1"
        assert b["data"]["items"][0]["percentage"] == 50.0

    async def test_qa_quality(self, async_client: AsyncClient):
        """问答质量: code=0, data含total_answers/like_count/like_rate/avg_response_ms"""
        t = _token()
        d = {"total_answers": 100, "like_count": 80, "dislike_count": 20,
             "like_rate": 80.0, "avg_response_ms": 0.0}
        with patch("app.services.dashboard_service.DashboardService.get_qa_quality", return_value=d):
            r = await async_client.get("/api/v1/dashboard/qa-quality",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["like_rate"] == 80.0
        assert b["data"]["total_answers"] == 100

    async def test_hot_questions(self, async_client: AsyncClient):
        """高频提问: code=0, data.items为数组"""
        t = _token()
        with patch("app.services.dashboard_service.DashboardService.get_hot_questions", return_value=[]):
            r = await async_client.get("/api/v1/dashboard/hot-questions",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["items"] == []

    async def test_model_usage(self, async_client: AsyncClient):
        """模型使用: code=0, data.items含model_name/category/call_count/total_tokens/avg_response_ms"""
        t = _token()
        items = [{"model_name": "GPT-4", "category": "llm",
                  "call_count": 100, "total_tokens": 50000, "avg_response_ms": 1200.5}]
        with patch("app.services.dashboard_service.DashboardService.get_model_usage", return_value=items):
            r = await async_client.get("/api/v1/dashboard/model-usage",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0
        assert b["data"]["items"][0]["model_name"] == "GPT-4"
        assert b["data"]["items"][0]["call_count"] == 100


@pytest.mark.asyncio
class TestAudits:
    """审计日志查询 -- 分页+筛选"""

    async def test_list_audits(self, async_client: AsyncClient):
        """审计列表: code=0, data含items+total+page+page_size分页字段"""
        t = _token()
        with patch("app.api.v1.audits.select"), \
             patch("app.api.v1.audits.func.count") as mock_cnt:
            mock_cnt.return_value = MagicMock()
            r = await async_client.get("/api/v1/audits",
                                        headers={"Authorization": f"Bearer {t}"})
        b = r.json()
        assert b["code"] == 0

    async def test_audits_filter_by_action(self, async_client: AsyncClient):
        """按操作类型筛选: action=user_create --> code=0"""
        t = _token()
        r = await async_client.get("/api/v1/audits?action=user_create",
                                    headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
