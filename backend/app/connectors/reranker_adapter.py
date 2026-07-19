"""
统一 Reranker 调用适配器。

支持兼容 API 接口的 Reranker（本地 BGE-Reranker-v2-m3 或云端）。
"""

import httpx

from app.models.model_config import ModelConfig
from app.utils.crypto import decrypt_api_key


class RerankerAdapter:
    """Reranker 调用适配器。"""

    @staticmethod
    async def rerank(
        model: ModelConfig,
        query: str,
        documents: list[str],
        top_n: int = 3,
    ) -> list[dict]:
        """对文档列表重排序。

        Args:
            model: Reranker 模型配置
            query: 查询文本
            documents: 候选文档列表
            top_n: 返回前 N 个结果

        Returns:
            排序后结果 [{index, score, text}, ...]
        """
        api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
        url = f"{model.api_base_url.rstrip('/')}/rerank"

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model.model_name,
            "query": query,
            "documents": documents,
            "top_n": top_n,
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        return data.get("results", [])

    @staticmethod
    async def test_connection(model: ModelConfig) -> tuple[bool, str, float | None]:
        """连通性测试。"""
        import time

        start = time.time()
        try:
            api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
            url = f"{model.api_base_url.rstrip('/')}/rerank"

            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    url,
                    json={
                        "model": model.model_name,
                        "query": "test",
                        "documents": ["test document"],
                    },
                    headers=headers,
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200 and response.json().get("results") is not None:
                    return True, "连接成功", round(latency, 1)
                return (
                    False,
                    f"HTTP {response.status_code}: {response.text[:200]}",
                    round(latency, 1),
                )
        except Exception as e:
            latency = (time.time() - start) * 1000
            return False, str(e), round(latency, 1)
