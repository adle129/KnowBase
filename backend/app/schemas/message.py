"""消息 Schema。"""

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1)


class MessageResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: str; conversation_id: str; role: str; content: str
    sources: list[dict] = []; model_id: str | None = None
    token_count: int | None = None; feedback: str | None = None
    created_at: str | None = None


class FeedbackRequest(BaseModel):
    feedback: str = Field(..., pattern=r"^(like|dislike)$")
