"""健康检查 Schema。"""

from pydantic import BaseModel


class HealthLivenessResponse(BaseModel):
    status: str; app: str; version: str
    timestamp: str; uptime_seconds: float


class DependencyCheck(BaseModel):
    status: str  # "up" | "down"
    latency_ms: float | None = None
    error: str | None = None


class ReadinessResponse(BaseModel):
    status: str  # "healthy" | "degraded"
    timestamp: str
    checks: dict[str, DependencyCheck]


class ModelHealthDetail(BaseModel):
    name: str; category: str; status: str
    call_count_today: int = 0
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0


class MetricsResponse(BaseModel):
    timestamp: str; uptime_seconds: float
    system: dict
    storage: dict
    application: dict
    models: dict
    connections: dict


class AlertItem(BaseModel):
    id: str; alert_type: str; level: str
    metric_name: str; current_value: float; threshold_value: float
    message: str | None = None
    acknowledged: bool = False
    created_at: str | None = None
