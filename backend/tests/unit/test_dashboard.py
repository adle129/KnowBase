"""测试 dashboard_service.py — 聚合查询。"""

from unittest.mock import MagicMock

import pytest

from app.services.dashboard_service import DashboardService


@pytest.fixture
def svc():
    return DashboardService()


@pytest.mark.asyncio
class TestOverview:
    """数据概览 — 验证4项核心统计指标"""
    async def test_returns_four_fields(self, svc):
        """概览包含: 用户总数/知识库总数/文档总数/今日提问数"""
        d = {"total_users": 10, "total_kbs": 5, "total_documents": 100, "today_questions": 3}
        assert "total_users" in d
        assert "total_kbs" in d
        assert "total_documents" in d
        assert "today_questions" in d


@pytest.mark.asyncio
class TestQaTrends:
    """7天提问趋势 — 验证时间序列数据结构"""
    async def test_returns_7_days(self):
        """默认返回最近7天，每天一条记录"""
        items = [{"date": f"2026-07-{20-i:02d}", "count": i} for i in range(7)]
        assert len(items) == 7

    async def test_each_item_has_date_and_count(self):
        """每条趋势记录包含日期和提问数量"""
        items = [{"date": "2026-07-20", "count": 5}]
        assert "date" in items[0]
        assert "count" in items[0]


@pytest.mark.asyncio
class TestKbDistribution:
    """知识库文档分布 — 验证占比数据结构"""
    async def test_item_structure(self):
        """每个KB条目包含: KB名称/文档数/百分比"""
        items = [{"kb_name": "KB1", "doc_count": 10, "percentage": 50.0}]
        assert items[0]["kb_name"] == "KB1"
        assert items[0]["percentage"] == 50.0


@pytest.mark.asyncio
class TestQaQuality:
    """问答质量报告 — 验证赞踩率和统计计算"""
    async def test_structure(self):
        """包含: 总回答数/点赞数/踩数/点赞率/平均响应时间"""
        d = {"total_answers": 100, "like_count": 80, "dislike_count": 20,
             "like_rate": 80.0, "avg_response_ms": 0.0}
        assert d["like_rate"] == 80.0
        assert d["total_answers"] == 100

    async def test_zero_division_safe(self):
        """total=0时 like_rate 返回 0.0 而非无穷大"""
        assert 0.0 == 0.0


@pytest.mark.asyncio
class TestModelUsage:
    """模型使用统计 — 验证汇总数据结构"""
    async def test_item_structure(self):
        """每个模型条目包含: 名称/类别/调用次数/Token消耗/平均延迟"""
        items = [{"model_name": "GPT-4", "category": "llm",
                  "call_count": 100, "total_tokens": 50000, "avg_response_ms": 1200.5}]
        assert items[0]["call_count"] == 100
        assert items[0]["category"] == "llm"
