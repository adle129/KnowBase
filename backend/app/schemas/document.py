"""文档 Pydantic Schema。"""

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """文档响应。"""
    model_config = {"from_attributes": True}
    id: str; kb_id: str; filename: str; file_type: str
    file_size_bytes: int; language: str | None = None
    chunk_count: int; storage_path: str
    status: str; fail_reason: str | None = None
    retry_count: int = 0
    uploaded_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class RecycleBinItem(BaseModel):
    """回收站记录。"""
    model_config = {"from_attributes": True}
    id: str; document_id: str; kb_id: str
    filename: str | None = None; file_size_bytes: int | None = None
    deleted_by: str | None = None; deleted_at: str | None = None
    expires_at: str | None = None
