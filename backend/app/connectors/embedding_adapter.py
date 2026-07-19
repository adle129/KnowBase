"""
统一 Embedding 调用适配器。

支持本地 BGE-M3 模型和兼容 OpenAI 接口的远程 Embedding API。
"""

import httpx

from app.models.model_config import ModelConfig
from app.utils.crypto import decrypt_api_key


class EmbeddingAdapter:
    """Embedding 调用适配器。"""

    @staticmethod
    async def embed(
        model: ModelConfig,
        texts: list[str],
    ) -> list[list[float]]:
        """批量文本向量化。

        Args:
            model: Embedding 模型配置
            texts: 文本列表

        Returns:
            向量列表，每个向量为 float 列表
        """
        api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
        url = f"{model.api_base_url.rstrip('/')}/embeddings"

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model.model_name,
            "input": texts,
        }
        if model.config:
            payload.update(
                {k: v for k, v in model.config.items() if k not in ("model", "input")}
            )

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        # 按索引排序后返回向量列表
        embeddings = sorted(data["data"], key=lambda x: x["index"])
        return [e["embedding"] for e in embeddings]

    @staticmethod
    async def test_connection(model: ModelConfig) -> tuple[bool, str, float | None]:
        """连通性测试。"""
        import time

        start = time.time()
        try:
            api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
            url = f"{model.api_base_url.rstrip('/')}/embeddings"

            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    url,
                    json={"model": model.model_name, "input": "test"},
                    headers=headers,
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200 and response.json().get("data"):
                    return True, "连接成功", round(latency, 1)
                return (
                    False,
                    f"HTTP {response.status_code}: {response.text[:200]}",
                    round(latency, 1),
                )
        except Exception as e:
            latency = (time.time() - start) * 1000
            return False, str(e), round(latency, 1)
