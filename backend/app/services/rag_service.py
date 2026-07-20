"""
RAG 核心编排服务。

串联：query语言检测 → 检索 → Prompt构建 → LLM流式调用 → 来源附注。
"""

import json
from typing import AsyncGenerator

from app.config import settings
from app.services.language_service import LanguageService
from app.services.retrieval_service import RetrievalService


class RagService:
    """RAG 编排服务。"""

    def __init__(self):
        self.retrieval = RetrievalService()

    async def query(
        self,
        question: str,
        history: list[dict] | None = None,
        kb_ids: list[str] | None = None,
        model_id: str | None = None,
        stream: bool = True,
    ) -> AsyncGenerator[str, None]:
        """执行 RAG 查询（流式）。

        Args:
            question: 用户问题
            history: 历史消息 [{role, content}, ...]
            kb_ids: 知识库ID列表（None=纯模型对话）
            model_id: LLM模型ID
            stream: 是否流式输出

        Yields:
            SSE event: "token" → chunk text
                       "sources" → 来源JSON
                       "done" → 完成信号
        """
        history = history or []

        # 1. 检索（如有知识库）
        sources = []
        if kb_ids:
            lang = LanguageService.detect_query_language(question)
            # 占位检索结果 — 后续由 retrieval_service + embedding 实现
            sources = await self._retrieve(question, kb_ids)

        # 2. 构建 Prompt
        system_prompt = self._build_prompt(lang := LanguageService.detect_query_language(question))
        context = self._build_context(sources)
        messages = self._build_messages(system_prompt, context, history, question)

        # 3. LLM 流式调用
        async for token in self._stream_llm(messages, model_id):
            yield f"event: token\ndata: {json.dumps({'content': token, 'delta': token})}\n\n"

        # 4. 来源
        if sources:
            yield f"event: sources\ndata: {json.dumps({'sources': sources})}\n\n"

        yield f"event: done\ndata: {json.dumps({'status': 'complete'})}\n\n"

        # 5. 无来源时
        if not sources and kb_ids:
            yield f"event: warning\ndata: {json.dumps({'message': '知识库中未找到相关资料'})}\n\n"

    async def _retrieve(self, question: str, kb_ids: list[str]) -> list[dict]:
        """执行检索。"""
        try:
            # 占位向量化 — 后续由 embedding_service 生成
            query_embedding = [0.0] * 1024
            results = await self.retrieval.search(
                question, query_embedding, kb_ids=kb_ids,
                top_k=settings.DEFAULT_TOP_K,
                similarity_threshold=settings.DEFAULT_SIMILARITY_THRESHOLD,
            )
            return [
                {"doc_name": r.get("chunk_text", "")[:50],
                 "kb_id": r.get("kb_id", ""), "chunk_text": r.get("chunk_text", ""),
                 "score": r.get("score", 0)}
                for r in results
            ]
        except Exception:
            return []

    def _build_prompt(self, lang: str) -> str:
        """构建 System Prompt。"""
        if lang == "zh":
            return (
                "你是企业知识库问答助手。请根据参考资料回答。\n"
                "如无相关资料，明确回复：'知识库中暂未找到相关资料'。\n"
                "回答时注明引用来源。"
            )
        return (
            "You are an enterprise KB Q&A assistant. Answer based on references.\n"
            "If no relevant info, state: 'No relevant information found.'.\n"
            "Cite sources in answers."
        )

    def _build_context(self, sources: list[dict]) -> str:
        if not sources:
            return ""
        parts = [f"[{i+1}] {s['chunk_text'][:500]}" for i, s in enumerate(sources[:5])]
        return "\n\n".join(parts)

    def _build_messages(
        self, system_prompt: str, context: str, history: list[dict], question: str,
    ) -> list[dict]:
        msgs = [{"role": "system", "content": system_prompt}]
        if context:
            msgs.append({"role": "system", "content": f"参考资料:\n{context}"})

        # 历史（最近10轮）
        for h in history[-20:]:
            msgs.append({"role": h.get("role", "user"), "content": h.get("content", "")})

        msgs.append({"role": "user", "content": question})
        return msgs

    async def _stream_llm(
        self, messages: list[dict], model_id: str | None,
    ) -> AsyncGenerator[str, None]:
        """流式调用 LLM（占位实现）。

        后续由 llm_adapter.stream_chat_completion 替代。
        """
        # 占位响应
        placeholder = "根据知识库中的相关资料，以下是您问题的回答。"
        for ch in placeholder:
            yield ch
            import asyncio
            await asyncio.sleep(0.01)


rag_service = RagService()
