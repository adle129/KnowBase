"""
用户组 Pydantic Schema。
"""

from pydantic import BaseModel, Field


class GroupCreate(BaseModel):
    """创建用户组请求。"""

    name: str = Field(..., min_length=1, max_length=128, description="组名")
    description: str | None = Field(default=None, description="描述")


class GroupUpdate(BaseModel):
    """更新用户组请求。"""

    name: str | None = Field(default=None, max_length=128, description="组名")
    description: str | None = Field(default=None, description="描述")


class AddMemberRequest(BaseModel):
    """添加成员请求。"""

    user_id: str = Field(..., description="用户ID")


class GroupResponse(BaseModel):
    """用户组响应。"""

    model_config = {"from_attributes": True}

    id: str
    name: str
    description: str | None = None
    created_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


class GroupMemberResponse(BaseModel):
    """组成员响应。"""

    id: str
    user_id: str
    group_id: str
    created_at: str | None = None
