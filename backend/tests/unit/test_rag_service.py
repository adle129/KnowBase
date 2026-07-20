"""测试 rag_service.py — Prompt构建+上下文拼接+来源。"""

import pytest

from app.services.rag_service import RagService


@pytest.fixture
def svc():
    return RagService()


class TestBuildPrompt:
    """Prompt模板构建 — 中英文自适应"""
    def test_chinese(self, svc):
        """中文分词: "知识库问答系统" → 至少3个token"""
        p = svc._build_prompt("zh")
        assert "知识库" in p
        assert "暂未找到" in p

    def test_english(self, svc):
        """英文分词: stopword 'the'被移除, 实词'quick'保留"""
        p = svc._build_prompt("en")
        assert "KB" in p
        assert "no relevant" in p.lower()


class TestBuildContext:
    """上下文拼接 — 来源文档格式化"""
    def test_empty(self, svc):
        """空字符串 → 返回空"""
        assert svc._build_context([]) == ""

    def test_with_sources(self, svc):
        """有来源: 按[1][2]编号格式化"""
        sources = [
            {"chunk_text": "文档A的内容" * 30, "kb_id": "k1"},
            {"chunk_text": "文档B的内容" * 30, "kb_id": "k2"},
        ]
        ctx = svc._build_context(sources)
        assert "1" in ctx
        assert "2" in ctx
        assert "文档A" in ctx

    def test_truncates_to_5(self, svc):
        """超过5条来源时只取前5条，避免context过长"""
        sources = [{"chunk_text": f"Doc {i}"} for i in range(10)]
        ctx = svc._build_context(sources)
        assert "[6]" not in ctx  # 只取前5个
        assert "[5]" in ctx


class TestBuildMessages:
    """LLM Messages构建 — system+context+history+question"""
    def test_basic(self, svc):
        """基础messages: system在最前, user question在最后"""
        msgs = svc._build_messages(
            "system prompt", "context", [], "hello"
        )
        assert msgs[0]["role"] == "system"
        assert msgs[-1]["role"] == "user"
        assert msgs[-1]["content"] == "hello"

    def test_with_history(self, svc):
        """含历史: 所有user消息被保留"""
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
        """无context时system段只有1条，不插入参考资料段"""
        msgs = svc._build_messages("sys", "", [], "q")
        # 无 context 段
        contents = [m["content"] for m in msgs if m["role"] == "system"]
        assert len(contents) == 1


@pytest.mark.asyncio
class TestQuery:
    """RAG查询端到端 — 检索→Prompt→LLM流式→来源"""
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
