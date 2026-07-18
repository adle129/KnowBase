"""
模型配置模型。

- ModelConfig: 可用的 AI 模型配置
- ModelUsageStats: 每日使用统计

支持四类模型: llm | embedding | reranker | multimodal
支持三种 Provider: openai | ollama | vllm
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ModelConfig(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """模型配置。

    Attributes:
        name: 模型显示名
        category: 类别 — llm|embedding|reranker|multimodal
        provider: Provider — openai|ollama|vllm|local
        api_base_url: API 基础 URL
        api_key_enc: 加密存储的 API Key
        model_name: 实际模型标识（gpt-4, bge-m3 等）
        supported_langs: 支持的语言，逗号分隔
        is_default: 是否为该类别默认模型
        is_enabled: 是否启用
        config: 额外参数（temperature、max_tokens 等）
        health_status: 健康状态 — healthy|unhealthy|unknown
        health_fail_count: 连续失败次数
        last_health_check: 上次健康检查时间
    """

    __tablename__ = "model_configs"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    api_base_url: Mapped[str | None] = mapped_column(String(512))
    api_key_enc: Mapped[str | None] = mapped_column(String)
    model_name: Mapped[str] = mapped_column(String(256), nullable=False)
    supported_langs: Mapped[str] = mapped_column(String(32), default="zh,en")
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    config: Mapped[dict | None] = mapped_column(JSONB, default=dict)
    health_status: Mapped[str] = mapped_column(
        String(16), default="unknown", server_default="unknown"
    )
    health_fail_count: Mapped[int] = mapped_column(Integer, default=0)
    last_health_check: Mapped[datetime | None] = mapped_column(
        nullable=True
    )

    def __repr__(self) -> str:
        return f"<ModelConfig {self.name} ({self.category})>"


class ModelUsageStats(Base, UUIDPrimaryKeyMixin):
    """模型每日使用统计。

    Attributes:
        model_id: 模型 ID
        date: 统计日期
        call_count: 调用次数
        total_tokens: 总 Token 消耗
        avg_response_ms: 平均响应时间（毫秒）
        error_count: 错误次数
    """

    __tablename__ = "model_usage_stats"

    model_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("model_configs.id", ondelete="CASCADE"),
        nullable=False,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)
    call_count: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    avg_response_ms: Mapped[float] = mapped_column(Float, default=0.0)
    error_count: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (
        UniqueConstraint("model_id", "date", name="uq_model_usage_date"),
    )
