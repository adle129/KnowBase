"""
混合检索服务。

向量检索 + BM25 关键词检索 → RRF 融合 → 可选 Reranker 重排序。
结果缓存到 Redis（TTL 1h），文档更新时主动失效。
"""

import hashlib
import json
import math

from app.config import settings
from app.connectors.vector_store import VectorStore


class RetrievalService:
    """混合检索服务。

    检索流程:
        1. Query 向量化
        2. 向量检索（Milvus）
        3. BM25 关键词检索（Milvus 全文索引）
        4. RRF 融合排序
        5. 过滤低于相似度阈值的结果
        6. 可选 BGE-Reranker 重排序
        7. 返回 top_k 结果
    """

    def __init__(self):
        self.vector_store = VectorStore()

    async def search(
        self,
        query: str,
        query_embedding: list[float],
        kb_ids: list[str] | None = None,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
        vector_weight: float | None = None,
        keyword_weight: float | None = None,
        use_reranker: bool = True,
    ) -> list[dict]:
        """混合检索入口。

        Args:
            query: 查询文本
            query_embedding: 查询向量
            kb_ids: 限定知识库
            top_k: 返回数量
            similarity_threshold: 相似度阈值
            vector_weight: RRF 向量权重
            keyword_weight: RRF 关键词权重
            use_reranker: 是否使用 Reranker

        Returns:
            [{chunk_text, kb_id, doc_id, score, rrf_score, rerank_score?}, ...]
        """
        _top_k = top_k or settings.DEFAULT_TOP_K
        _thresh = similarity_threshold or settings.DEFAULT_SIMILARITY_THRESHOLD
        _v_weight = vector_weight or settings.DEFAULT_VECTOR_WEIGHT
        _k_weight = keyword_weight or settings.DEFAULT_KEYWORD_WEIGHT

        # 1. 查缓存
        cache_key = self._cache_key(query, kb_ids, _top_k)
        cached = await self._cache_get(cache_key)
        if cached is not None:
            return cached

        # 2. 向量检索
        vector_results = await self.vector_store.search(
            query_embedding, kb_ids=kb_ids, top_k=_top_k * 2,
            similarity_threshold=_thresh * 0.5,
        )

        # 3. BM25 检索（占位 — 后续通过 Milvus full-text search 实现）
        bm25_results = await self._bm25_search(query, kb_ids, _top_k * 2)

        # 4. RRF 融合
        fused = self._rrf_fusion(
            vector_results, bm25_results,
            vector_weight=_v_weight, keyword_weight=_k_weight,
        )

        # 5. 过滤 + 排序
        filtered = [r for r in fused if r["score"] >= _thresh]
        ranked = sorted(filtered, key=lambda x: x["score"], reverse=True)[:_top_k]

        # 6. Reranker（占位 — 后续连接 BGE-Reranker）
        if use_reranker and ranked:
            ranked = await self._rerank(query, ranked)

        # 7. 写缓存
        await self._cache_set(cache_key, ranked)

        return ranked

    # ================================================================
    # RRF
    # ================================================================

    def _rrf_fusion(
        self,
        vector_results: list[dict],
        bm25_results: list[dict],
        vector_weight: float,
        keyword_weight: float,
        k: int = 60,
    ) -> list[dict]:
        """RRF 融合向量和 BM25 结果。

        RRF(rank) = Σ 1 / (k + rank_i)

        Args:
            vector_results: 向量检索结果
            bm25_results: BM25 检索结果
            vector_weight: RRF 向量权重
            keyword_weight: RRF 关键词权重
            k: RRF 常数

        Returns:
            融合后结果列表
        """
        scores: dict[str, dict] = {}

        for rank, item in enumerate(vector_results):
            chunk_id = item["id"]
            if chunk_id not in scores:
                scores[chunk_id] = dict(item)
            rrf = 1.0 / (k + rank + 1) * vector_weight
            scores[chunk_id]["rrf_score"] = scores[chunk_id].get("rrf_score", 0) + rrf
            scores[chunk_id]["score"] = scores[chunk_id]["rrf_score"]

        for rank, item in enumerate(bm25_results):
            chunk_id = item["id"]
            if chunk_id not in scores:
                scores[chunk_id] = dict(item)
            rrf = 1.0 / (k + rank + 1) * keyword_weight
            scores[chunk_id]["rrf_score"] = scores[chunk_id].get("rrf_score", 0) + rrf
            scores[chunk_id]["score"] = scores[chunk_id]["rrf_score"]

        return list(scores.values())

    # ================================================================
    # BM25
    # ================================================================

    async def _bm25_search(
        self, query: str, kb_ids: list[str] | None, top_k: int,
    ) -> list[dict]:
        """BM25 关键词检索。

        后续通过 Milvus 2.4 内置全文索引实现。
        当前返回空列表（向量检索 + RRF 已满足初步需求）。
        """
        return []

    # ================================================================
    # Reranker
    # ================================================================

    async def _rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        """BGE-Reranker 重排序。

        后续通过 RerankerAdapter 调用。
        当前返回原始顺序。
        """
        return candidates

    # ================================================================
    # 缓存
    # ================================================================

    @staticmethod
    def _cache_key(query: str, kb_ids: list[str] | None, top_k: int) -> str:
        payload = json.dumps({"q": query, "kb": sorted(kb_ids or []), "k": top_k})
        return f"rag:cache:{hashlib.md5(payload.encode()).hexdigest()}"

    async def _cache_get(self, key: str) -> list[dict] | None:
        try:
            import redis.asyncio as aioredis
            r = aioredis.from_url(settings.REDIS_URL)
            data = await r.get(key)
            await r.aclose()
            if data:
                return json.loads(data)
        except Exception:
            pass
        return None

    async def _cache_set(self, key: str, results: list[dict]) -> None:
        try:
            import redis.asyncio as aioredis
            r = aioredis.from_url(settings.REDIS_URL)
            await r.setex(key, settings.RETRIEVAL_CACHE_TTL, json.dumps(results))
            await r.aclose()
        except Exception:
            pass

    async def invalidate_cache(self, kb_id: str) -> None:
        """文档更新时失效相关缓存。

        由于缓存 key 含 kb_ids hash，简单实现：用 Redis keys 模式删除。
        后续优化为更精细的失效策略。
        """
        try:
            import redis.asyncio as aioredis
            r = aioredis.from_url(settings.REDIS_URL)
            # 模式匹配删除（生产环境用 SCAN 而非 KEYS）
            cursor = 0
            while True:
                cursor, keys = await r.scan(cursor, match="rag:cache:*", count=100)
                if keys:
                    await r.delete(*keys)
                if cursor == 0:
                    break
            await r.aclose()
        except Exception:
            pass
