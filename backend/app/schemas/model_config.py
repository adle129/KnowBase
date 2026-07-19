"""
模型配置 Pydantic Schema。
"""

from pydantic import BaseModel, Field


class ModelCreateRequest(BaseModel):
    """添加模型请求。"""

    name: str = Field(..., min_length=1, max_length=128, description="模型显示名")
    category: str = Field(..., pattern=r"^(llm|embedding|reranker|multimodal)$", description="类别")
    provider: str = Field(..., pattern=r"^(openai|ollama|vllm|local)$", description="Provider")
    api_base_url: str | None = Field(default=None, max_length=512, description="API 基础 URL")
    api_key: str | None = Field(default=None, description="API Key（明文，存储时加密）")
    model_name: str = Field(..., min_length=1, max_length=256, description="实际模型名")
    supported_langs: str = Field(default="zh,en", max_length=32, description="支持的语言")
    is_default: bool = Field(default=False, description="是否设为默认")
    config: dict = Field(default={}, description="额外参数")


class ModelUpdateRequest(BaseModel):
    """更新模型请求。"""

    name: str | None = Field(default=None, max_length=128, description="模型显示名")
    api_base_url: str | None = Field(default=None, max_length=512, description="API 基础 URL")
    api_key: str | None = Field(default=None, description="API Key（留空则不更新）")
    model_name: str | None = Field(default=None, max_length=256, description="实际模型名")
    supported_langs: str | None = Field(default=None, max_length=32, description="支持的语言")
    is_enabled: bool | None = Field(default=None, description="是否启用")
    config: dict | None = Field(default=None, description="额外参数")


class ModelResponse(BaseModel):
    """模型响应。"""

    model_config = {"from_attributes": True}

    id: str
    name: str
    category: str
    provider: str
    api_base_url: str | None = None
    model_name: str
    supported_langs: str
    is_default: bool
    is_enabled: bool
    config: dict | None = None
    health_status: str
    health_fail_count: int
    last_health_check: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ModelUsageStatsResponse(BaseModel):
    """模型使用统计响应。"""

    date: str
    call_count: int
    total_tokens: int
    avg_response_ms: float
    error_count: int


class TestConnectionResponse(BaseModel):
    """连通性测试响应。"""

    success: bool
    message: str
    latency_ms: float | None = None
