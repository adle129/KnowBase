"""对话 Schema。"""

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str = Field(default="新对话", max_length=512)
    model_id: str | None = None
    kb_ids: list[str] = Field(default=[])


class ConversationUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=512)


class ConversationResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: str; user_id: str; title: str
    model_id: str | None = None; kb_ids: list[str] = []
    message_count: int = 0
    created_at: str | None = None; updated_at: str | None = None
