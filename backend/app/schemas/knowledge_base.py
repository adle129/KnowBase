"""
知识库 Pydantic Schema。
"""

from pydantic import BaseModel, Field


class KnowledgeBaseCreate(BaseModel):
    """创建知识库请求。"""

    name: str = Field(..., min_length=1, max_length=256, description="名称")
    description: str | None = Field(default=None, description="描述")
    visibility: str = Field(default="private", pattern=r"^(public|private)$", description="可见性")


class KnowledgeBaseUpdate(BaseModel):
    """更新知识库请求。"""

    name: str | None = Field(default=None, max_length=256, description="名称")
    description: str | None = Field(default=None, description="描述")
    visibility: str | None = Field(default=None, pattern=r"^(public|private)$", description="可见性")
    storage_limit_mb: int | None = Field(default=None, ge=1, description="存储上限(MB)")
    chunk_config: dict | None = Field(default=None, description="分块配置覆盖")


class PermissionGrant(BaseModel):
    """授予/撤销权限请求。"""

    target_type: str = Field(..., pattern=r"^(user|group)$", description="目标类型")
    target_id: str = Field(..., description="目标ID")


class KnowledgeBaseResponse(BaseModel):
    """知识库响应。"""

    model_config = {"from_attributes": True}

    id: str
    name: str
    description: str | None = None
    visibility: str
    chunk_config: dict | None = None
    storage_limit_mb: int
    doc_count: int
    total_size_bytes: int
    created_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class PermissionResponse(BaseModel):
    """权限记录响应。"""

    id: str
    kb_id: str
    target_type: str
    target_id: str
    granted_by: str | None = None
    created_at: str | None = None
