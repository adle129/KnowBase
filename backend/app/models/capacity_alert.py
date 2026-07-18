"""
容量告警模型。

记录系统容量指标超过阈值时生成的告警。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, utcnow


class CapacityAlert(Base, UUIDPrimaryKeyMixin):
    """容量告警。

    Attributes:
        alert_type: 告警类型 — disk_usage|memory_usage|error_rate|model_unhealthy
        level: 告警级别 — warning|critical
        metric_name: 指标名
        current_value: 当前值
        threshold_value: 阈值
        message: 告警描述
        acknowledged: 是否已确认
        acknowledged_by: 确认人
        resolved_at: 告警恢复时间
    """

    __tablename__ = "capacity_alerts"

    alert_type: Mapped[str] = mapped_column(String(64), nullable=False)
    level: Mapped[str] = mapped_column(String(16), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)
    current_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(default=utcnow, nullable=False)  # type: ignore[valid-type]

    def __repr__(self) -> str:
        return f"<CapacityAlert {self.alert_type} {self.level}>"
