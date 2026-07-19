"""
统一 LLM 调用适配器。

屏蔽不同 Provider（OpenAI / Ollama / vLLM）的差异，
对外提供统一的 chat_completion 接口。
"""

from typing import AsyncGenerator

import httpx

from app.models.model_config import ModelConfig
from app.utils.crypto import decrypt_api_key


class LLMAdapter:
    """LLM 调用适配器。

    支持 OpenAI 兼容接口、Ollama 和 vLLM。
    通过 api_base_url + model_name + api_key 调用。
    """

    @staticmethod
    async def chat_completion(
        model: ModelConfig,
        messages: list[dict],
        stream: bool = False,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict:
        """同步（非流式）对话请求。

        Args:
            model: 模型配置
            messages: 对话消息列表
            stream: 是否流式（非流式调用忽略，流式用 stream_chat_completion）
            temperature: 温度参数
            max_tokens: 最大 Token 数

        Returns:
            OpenAI 兼容格式的响应 dict
        """
        api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
        url = f"{model.api_base_url.rstrip('/')}/chat/completions"

        payload = {
            "model": model.model_name,
            "messages": messages,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        # 合并模型自定义参数
        if model.config:
            payload.update({k: v for k, v in model.config.items()
                          if k not in ("model", "messages")})

        headers = {
            "Content-Type": "application/json",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

    @staticmethod
    async def stream_chat_completion(
        model: ModelConfig,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """流式对话请求（SSE）。

        逐行产出 Delta Text，供上层 SSE 端点使用。

        Args:
            model: 模型配置
            messages: 对话消息列表
            temperature: 温度参数
            max_tokens: 最大 Token 数

        Yields:
            每段 Delta Text 字符串
        """
        api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
        url = f"{model.api_base_url.rstrip('/')}/chat/completions"

        payload = {
            "model": model.model_name,
            "messages": messages,
            "stream": True,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if model.config:
            payload.update({k: v for k, v in model.config.items()
                          if k not in ("model", "messages", "stream")})

        headers = {
            "Content-Type": "application/json",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        async with httpx.AsyncClient(timeout=300) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as resp:
                resp.raise_for_status()
                import json
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            continue

    @staticmethod
    async def test_connection(model: ModelConfig) -> tuple[bool, str, float | None]:
        """连通性测试。

        发送 "ping" 消息，验证模型可达。

        Args:
            model: 模型配置

        Returns:
            (成功, 消息, 延迟毫秒)
        """
        import time
        start = time.time()
        try:
            api_key = decrypt_api_key(model.api_key_enc) if model.api_key_enc else ""
            url = f"{model.api_base_url.rstrip('/')}/chat/completions"

            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"

            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(
                    url,
                    json={
                        "model": model.model_name,
                        "messages": [{"role": "user", "content": "ping"}],
                        "max_tokens": 5,
                    },
                    headers=headers,
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200:
                    data = response.json()
                    if data.get("choices"):
                        return True, "连接成功", round(latency, 1)
                    return False, f"返回数据异常: {data}", round(latency, 1)
                return False, f"HTTP {response.status_code}: {response.text[:200]}", round(latency, 1)
        except Exception as e:
            latency = (time.time() - start) * 1000
            return False, str(e), round(latency, 1)
