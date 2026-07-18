"""
通用 Pydantic Schema。

定义统一的 API 响应格式和分页模型。
"""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """统一 API 响应格式。

    Attributes:
        code: 业务状态码，0 表示成功
        message: 提示信息
        data: 响应数据，可为 None
    """

    code: int = Field(default=0, description="业务状态码，0=成功")
    message: str = Field(default="success", description="提示信息")
    data: T | None = Field(default=None, description="响应数据")

    @classmethod
    def ok(cls, data: T = None, message: str = "success") -> "APIResponse[T]":
        """快速构建成功响应。"""
        return cls(code=0, message=message, data=data)

    @classmethod
    def fail(cls, code: int, message: str) -> "APIResponse":
        """快速构建失败响应。"""
        return cls(code=code, message=message, data=None)


class PaginatedData(BaseModel, Generic[T]):
    """分页数据模型。

    Attributes:
        items: 数据列表
        total: 总记录数
        page: 当前页码
        page_size: 每页记录数
        pages: 总页数
    """

    items: list[T] = Field(description="数据列表")
    total: int = Field(description="总记录数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页记录数")

    @property
    def pages(self) -> int:
        """总页数。"""
        if self.page_size <= 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size
