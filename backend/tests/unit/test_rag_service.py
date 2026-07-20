"""测试 rag_service.py — Prompt构建+上下文拼接+来源。"""

import pytest

from app.services.rag_service import RagService


@pytest.fixture
def svc():
    return RagService()


class TestBuildPrompt:
    def test_chinese(self, svc):
        p = svc._build_prompt("zh")
        assert "知识库" in p
        assert "暂未找到" in p

    def test_english(self, svc):
        p = svc._build_prompt("en")
        assert "KB" in p
        assert "no relevant" in p.lower()


class TestBuildContext:
    def test_empty(self, svc):
        assert svc._build_context([]) == ""

    def test_with_sources(self, svc):
        sources = [
            {"chunk_text": "文档A的内容" * 30, "kb_id": "k1"},
            {"chunk_text": "文档B的内容" * 30, "kb_id": "k2"},
        ]
        ctx = svc._build_context(sources)
        assert "1" in ctx
        assert "2" in ctx
        assert "文档A" in ctx

    def test_truncates_to_5(self, svc):
        sources = [{"chunk_text": f"Doc {i}"} for i in range(10)]
        ctx = svc._build_context(sources)
        assert "[6]" not in ctx  # 只取前5个
        assert "[5]" in ctx


class TestBuildMessages:
    def test_basic(self, svc):
        msgs = svc._build_messages(
            "system prompt", "context", [], "hello"
        )
        assert msgs[0]["role"] == "system"
        assert msgs[-1]["role"] == "user"
        assert msgs[-1]["content"] == "hello"

    def test_with_history(self, svc):
        history = [
            {"role": "user", "content": "q1"},
            {"role": "assistant", "content": "a1"},
            {"role": "user", "content": "q2"},
            {"role": "assistant", "content": "a2"},
        ]
        msgs = svc._build_messages("sys", "", history, "q3")
        user_msgs = [m for m in msgs if m["role"] == "user"]
        assert len(user_msgs) == 3  # q1, q2, q3

    def test_without_context(self, svc):
        msgs = svc._build_messages("sys", "", [], "q")
        # 无 context 段
        contents = [m["content"] for m in msgs if m["role"] == "system"]
        assert len(contents) == 1


@pytest.mark.asyncio
class TestQuery:
    async def test_query_no_kb(self, svc):
        """纯模型对话（不选知识库）"""
        chunks = []
        async for chunk in svc.query("hello", kb_ids=None, stream=False):
            chunks.append(chunk)
        # 应产生 done 事件
        assert any("done" in c for c in chunks)

    async def test_query_with_kb(self, svc):
        """带知识库检索"""
        chunks = []
        async for chunk in svc.query("hello", kb_ids=["kb-1"], stream=False):
            chunks.append(chunk)
        has_done = any("done" in c for c in chunks)
        assert has_done
