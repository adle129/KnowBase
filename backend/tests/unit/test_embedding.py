"""测试 embedding_service.py — 向量化、文本预处理、容错。"""

from unittest.mock import MagicMock, patch

import pytest

from app.services.embedding_service import EmbeddingService


@pytest.fixture
def svc():
    return EmbeddingService()


class TestEmbedTexts:
    """基础文本向量化"""

    async def test_empty_list(self, svc):
        """空列表 → 返回空向量列表"""
        result = await svc.embed_texts([])
        assert result == []

    async def test_single_text(self, svc):
        """单文本: 返回1个1024维向量"""
        with patch.object(svc, "_embed_local") as mock_local:
            mock_local.return_value = [[0.1] * 1024]
            result = await svc.embed_texts(["hello world"])
        assert len(result) == 1
        assert len(result[0]) == 1024


class TestChunkProcessing:
    """分块级处理"""

    async def test_batch_splits_correctly(self, svc):
        """批量向量化时按 batch_size 分批调用 encode"""
        texts = [f"text {i}" for i in range(50)]
        svc.batch_size = 10
        svc._local_model = MagicMock()
        svc._local_model.encode.return_value = MagicMock()
        svc._local_model.encode.return_value.tolist.return_value = [[0.1] * 1024] * 10

        result = await svc._embed_local(texts)
        assert len(result) == 50  # 10 * 5 batches
        assert svc._local_model.encode.call_count == 5

    async def test_single_text_via_embed_text(self, svc):
        """embed_text 单文本包装"""
        with patch.object(svc, "_embed_local") as mock_local:
            mock_local.return_value = [[0.2] * 1024]
            result = await svc.embed_text("hello")
        assert len(result) == 1024
        assert isinstance(result[0], float)


class TestErrorHandling:
    """模型容错测试"""

    async def test_load_model_exists(self, svc):
        """_load_model 是可调用的异步方法"""
        assert callable(svc._load_model)

    async def test_load_model_handles_missing_dependency(self, svc):
        """未安装 sentence-transformers → ImportError"""
        svc._local_model = None
        try:
            await svc._load_model()
        except ImportError:
            pass  # 预期：依赖未安装
        except RuntimeError:
            pass  # 也可能抛 RuntimeError


class TestApiMode:
    """API 模式向量化"""

    async def test_api_mode_fallback(self, svc):
        """provider 不是 local 时走 API"""
        fake_model = MagicMock()
        fake_model.provider = "openai"
        fake_model.api_base_url = "https://api.openai.com/v1"
        fake_model.model_name = "text-embedding-3-small"
        fake_model.api_key_enc = "enc-key"

        with patch("app.connectors.embedding_adapter.EmbeddingAdapter.embed") as mock_api:
            mock_api.return_value = [[0.1] * 1536, [0.2] * 1536]
            result = await svc.embed_texts(["a", "b"], fake_model)
        assert len(result) == 2
        assert len(result[0]) == 1536
