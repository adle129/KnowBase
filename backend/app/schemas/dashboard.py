"""管理看板 Schema。"""

from pydantic import BaseModel, Field


class OverviewResponse(BaseModel):
    """数据概览。"""
    total_users: int = 0
    total_kbs: int = 0
    total_documents: int = 0
    today_questions: int = 0


class QaTrendItem(BaseModel):
    """7天提问趋势条目。"""
    date: str
    count: int


class QaTrendResponse(BaseModel):
    """7天提问趋势。"""
    items: list[QaTrendItem] = []


class KbDistributionItem(BaseModel):
    """知识库文档占比。"""
    kb_name: str
    doc_count: int
    percentage: float


class KbDistributionResponse(BaseModel):
    """知识库分布。"""
    items: list[KbDistributionItem] = []


class QaQualityResponse(BaseModel):
    """问答质量报告。"""
    total_answers: int = 0
    like_count: int = 0
    dislike_count: int = 0
    like_rate: float = 0.0
    avg_response_ms: float = 0.0


class HotQuestionItem(BaseModel):
    """高频提问词云条目。"""
    word: str
    count: int


class HotQuestionsResponse(BaseModel):
    """高频提问。"""
    items: list[HotQuestionItem] = []


class ModelUsageItem(BaseModel):
    """模型使用汇总条目。"""
    model_name: str
    category: str
    call_count: int
    total_tokens: int
    avg_response_ms: float


class ModelUsageResponse(BaseModel):
    """模型使用汇总。"""
    items: list[ModelUsageItem] = []


class AuditLogResponse(BaseModel):
    """审计日志响应。"""
    model_config = {"from_attributes": True}
    id: str
    action: str
    operator_id: str | None = None
    operator_ip: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    detail: dict | None = None
    created_at: str | None = None
