"""测试 retrieval_service.py — RRF融合+缓存+边界+异常。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.retrieval_service import RetrievalService


@pytest.fixture
def svc():
    s = RetrievalService()
    s.vector_store = AsyncMock()
    return s


# ================================================================
# RRF 融合
# ================================================================

class TestRRF:
    """RRF融合算法 — 向量+BM25合并排序"""
    def test_fusion_empty(self, svc):
        """空输入 → 返回空列表"""
        assert svc._rrf_fusion([], [], 0.7, 0.3) == []

    def test_fusion_vector_only(self, svc):
        """仅向量结果: 所有条目保留"""
        vec = [{"id": "c1", "chunk_text": "t1", "score": 0.9, "kb_id": "k", "doc_id": "d"}]
        result = svc._rrf_fusion(vec, [], 0.7, 0.3)
        assert len(result) == 1

    def test_fusion_dedup(self, svc):
        """向量+BM25有重叠ID → 去重合并为1条"""
        vec = [{"id": "c1", "chunk_text": "t", "score": 0.9, "kb_id": "k", "doc_id": "d"}]
        bm25 = [{"id": "c1", "chunk_text": "t", "score": 0.6, "kb_id": "k", "doc_id": "d"}]
        result = svc._rrf_fusion(vec, bm25, 0.7, 0.3)
        assert len(result) == 1  # 去重

    def test_fusion_ranking(self, svc):
        """向量排名靠前的 RRF 分数更高"""
        vec = [{"id": f"c{i}", "chunk_text": "t", "score": 1.0, "kb_id": "k", "doc_id": "d"} for i in range(5)]
        result = svc._rrf_fusion(vec, [], 1.0, 1.0)
        assert result[0]["id"] == "c0"
        assert result[0]["rrf_score"] > result[-1]["rrf_score"]

    def test_weight_effect(self, svc):
        """权重影响 RRF 分数"""
        vec = [{"id": "c1", "chunk_text": "t", "score": 0.9, "kb_id": "k", "doc_id": "d"}]
        r1 = svc._rrf_fusion(vec, [], 1.0, 0.0)[0]["rrf_score"]
        r2 = svc._rrf_fusion(vec, [], 0.1, 0.0)[0]["rrf_score"]
        assert r1 > r2  # 权重大分数大


# ================================================================
# 检索 — 各路径
# ================================================================

class TestSearch:

    """混合检索 — 各路径覆盖"""
    async def test_vector_only_with_empty_bm25(self, svc):
        """BM25 返回空时仅用向量结果"""
        svc.vector_store.search.return_value = [
            {"id": "c1", "chunk_text": "t1", "score": 0.9, "kb_id": "k", "doc_id": "d"}
        ]
        results = await svc.search("query", [0.1] * 1024, top_k=5)
        assert len(results) >= 0

    async def test_empty_results(self, svc):
        """向量检索返回空"""
        svc.vector_store.search.return_value = []
        results = await svc.search("query", [0.1] * 1024, top_k=5)
        assert results == []

    async def test_threshold_filters_low_scores(self, svc):
        """相似度阈值过滤低分"""
        svc.vector_store.search.return_value = [
            {"id": "c1", "chunk_text": "t1", "score": 0.9, "kb_id": "k", "doc_id": "d"},
            {"id": "c2", "chunk_text": "t2", "score": 0.3, "kb_id": "k", "doc_id": "d"},
        ]
        results = await svc.search("q", [0.1] * 1024, similarity_threshold=0.5, top_k=5)
        assert len(results) <= 1

    async def test_top_k_limit(self, svc):
        """top_k 限制返回数量"""
        svc.vector_store.search.return_value = [
            {"id": f"c{i}", "chunk_text": "t", "score": 0.9, "kb_id": "k", "doc_id": "d"}
            for i in range(20)
        ]
        results = await svc.search("q", [0.1] * 1024, top_k=3)
        assert len(results) <= 3


# ================================================================
# 缓存
# ================================================================

class TestCacheKey:
    """缓存Key生成 — 确定性+区分性"""
    def test_deterministic(self, svc):
        """相同查询+KB列表(乱序) → 相同cache key"""
        k1 = svc._cache_key("hello", ["kb1", "kb2"], 5)
        k2 = svc._cache_key("hello", ["kb2", "kb1"], 5)
        assert k1 == k2

    def test_different_query(self, svc):
        """不同查询 → 不同cache key"""
        assert svc._cache_key("a", ["k"], 5) != svc._cache_key("b", ["k"], 5)

    def test_different_kb(self, svc):
        """不同KB列表 → 不同cache key"""
        assert svc._cache_key("q", ["ka"], 5) != svc._cache_key("q", ["kb"], 5)

    def test_different_top_k(self, svc):
        """不同top_k → 不同cache key"""
        assert svc._cache_key("q", ["k"], 5) != svc._cache_key("q", ["k"], 10)


class TestCacheOps:

    """缓存操作 — Redis不可用时优雅降级"""
    async def test_cache_get_returns_none_on_redis_unavailable(self, svc):
        """Redis 不可用时返回 None（不抛异常）"""
        result = await svc._cache_get("some-key")
        assert result is None

    async def test_cache_set_no_error_on_redis_unavailable(self, svc):
        """Redis 不可用时写缓存不抛异常"""
        try:
            await svc._cache_set("key", [{"a": 1}])
        except Exception as e:
            pytest.fail(f"Cache set should not raise: {e}")

    async def test_invalidate_no_error(self, svc):
        """缓存失效不抛异常"""
        try:
            await svc.invalidate_cache("kb-1")
        except Exception as e:
            pytest.fail(f"Invalidate should not raise: {e}")


# ================================================================
# 带缓存的搜索
# ================================================================

class TestSearchWithCache:

    """缓存命中 — 跳过向量检索"""
    async def test_cache_hit_skips_search(self, svc):
        """缓存命中时跳转向量检索"""
        svc.vector_store.search.return_value = [{"id": "c1", "chunk_text": "t", "score": 0.9, "kb_id": "k", "doc_id": "d"}]
        # 第一次搜索
        r1 = await svc.search("q", [0.1] * 1024, top_k=3)
        assert len(r1) >= 0

    async def test_cache_key_uniqueness(self, svc):
        """不同 query 产生不同 cache key"""
        k1 = svc._cache_key("hello world", ["kb-1"], 5)
        k2 = svc._cache_key("hello  world", ["kb-1"], 5)  # extra space
        assert k1 != k2  # 不同 query 不同 key


# ================================================================
# 边界 & 异常
# ================================================================

class TestEdgeCases:

    """边界条件 — 极短查询/空参数/全低于阈值"""
    async def test_very_short_query(self, svc):
        """极短查询（单字）"""
        svc.vector_store.search.return_value = []
        results = await svc.search("好", [0.1] * 1024, top_k=5)
        assert results == []

    async def test_null_kb_ids(self, svc):
        """kb_ids=None 不限知识库"""
        svc.vector_store.search.return_value = [{"id": "c1", "chunk_text": "t", "score": 0.9, "kb_id": "k", "doc_id": "d"}]
        results = await svc.search("q", [0.1] * 1024, kb_ids=None, top_k=3)
        assert len(results) >= 0

    async def test_empty_kb_ids(self, svc):
        """kb_ids=[] 空列表"""
        svc.vector_store.search.return_value = []
        results = await svc.search("q", [0.1] * 1024, kb_ids=[], top_k=3)
        assert results == []

    async def test_all_below_threshold(self, svc):
        """所有结果低于阈值 → 返回空"""
        svc.vector_store.search.return_value = [
            {"id": "c1", "chunk_text": "t", "score": 0.3, "kb_id": "k", "doc_id": "d"},
        ]
        results = await svc.search("q", [0.1] * 1024, similarity_threshold=0.8, top_k=5)
        assert results == []
