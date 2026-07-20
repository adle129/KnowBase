"""
向量化服务。

默认使用本地 BGE-M3 模型，同时支持通过 API 调用远程 Embedding 服务。
批量向量化以提高吞吐量。
"""

from app.config import settings
from app.connectors.embedding_adapter import EmbeddingAdapter


class EmbeddingService:
    """文本向量化服务。

    优先使用本地 BGE-M3 模型，配置为 API 模式时通过 Adapter 调用远程服务。
    """

    def __init__(self):
        self._local_model = None
        self.batch_size = settings.EMBEDDING_BATCH_SIZE

    async def embed_texts(
        self, texts: list[str], model_config=None,
    ) -> list[list[float]]:
        """批量文本向量化。

        Args:
            texts: 文本列表
            model_config: 嵌入模型配置（可选，默认使用本地 BGE-M3）

        Returns:
            向量列表
        """
        if not texts:
            return []

        # 如果提供了 model_config 且是 API 模式，走远程
        if model_config and model_config.provider != "local":
            return await EmbeddingAdapter.embed(model_config, texts)

        # 本地模式
        return await self._embed_local(texts)

    async def embed_text(self, text: str, model_config=None) -> list[float]:
        """单文本向量化。

        Args:
            text: 单个文本
            model_config: 嵌入模型配置

        Returns:
            向量
        """
        results = await self.embed_texts([text], model_config)
        return results[0] if results else []

    async def _embed_local(self, texts: list[str]) -> list[list[float]]:
        """本地 BGE-M3 向量化。

        使用 sentence-transformers 加载模型。
        """
        if self._local_model is None:
            await self._load_model()

        embeddings = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_embeddings = self._local_model.encode(
                batch, normalize_embeddings=True
            )
            embeddings.extend(batch_embeddings.tolist())

        return embeddings

    async def _load_model(self):
        """加载本地 BGE-M3 模型。"""
        try:
            from sentence_transformers import SentenceTransformer
            self._local_model = SentenceTransformer(
                settings.EMBEDDING_LOCAL_MODEL,
                device=settings.EMBEDDING_DEVICE,
            )
        except ImportError:
            raise ImportError(
                "sentence-transformers 未安装。"
                "请运行: pip install sentence-transformers"
            )
        except Exception as e:
            raise RuntimeError(f"加载 Embedding 模型失败: {e}")
