"""
全局异常处理器。

将应用内所有未捕获异常统一转换为标准 JSON 响应格式:
    { "code": <error_code>, "message": "<human-readable>", "data": null }
"""

import traceback

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.utils.logging import get_logger

logger = get_logger(__name__)


class AppException(Exception):
    """应用级异常基类。

    所有业务异常应继承此类，由全局处理器统一捕获并返回标准格式。

    Attributes:
        code: 业务错误码（整数）
        message: 人类可读的错误描述
        status_code: HTTP 状态码
    """

    def __init__(
        self,
        code: int = 5000,
        message: str = "服务器内部错误",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# ============================================================
# 预定义异常
# ============================================================

class NotFoundError(AppException):
    """资源不存在"""

    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=4004, message=message, status_code=status.HTTP_404_NOT_FOUND)


class AuthenticationError(AppException):
    """认证失败"""

    def __init__(self, message: str = "认证失败，请重新登录"):
        super().__init__(code=4001, message=message, status_code=status.HTTP_401_UNAUTHORIZED)


class AuthorizationError(AppException):
    """权限不足"""

    def __init__(self, message: str = "权限不足"):
        super().__init__(code=4003, message=message, status_code=status.HTTP_403_FORBIDDEN)


class ValidationError(AppException):
    """参数校验失败"""

    def __init__(self, message: str = "请求参数校验失败"):
        super().__init__(code=4000, message=message, status_code=status.HTTP_400_BAD_REQUEST)


class ConflictError(AppException):
    """资源冲突（如重复创建）"""

    def __init__(self, message: str = "资源冲突"):
        super().__init__(code=4009, message=message, status_code=status.HTTP_409_CONFLICT)


class ServiceUnavailableError(AppException):
    """服务不可用（如依赖服务宕机）"""

    def __init__(self, message: str = "服务暂时不可用"):
        super().__init__(
            code=5003, message=message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE
        )


class RateLimitError(AppException):
    """请求频率超限"""

    def __init__(self, message: str = "请求过于频繁，请稍后再试"):
        super().__init__(
            code=4029, message=message, status_code=status.HTTP_429_TOO_MANY_REQUESTS
        )


# ============================================================
# 处理器注册
# ============================================================

def register_exception_handlers(app: FastAPI) -> None:
    """向 FastAPI 应用注册全局异常处理器。

    Args:
        app: FastAPI 应用实例
    """

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        """处理应用级异常"""
        logger.warning(
            "app_exception",
            code=exc.code,
            message=exc.message,
            path=str(request.url),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "code": exc.code,
                "message": exc.message,
                "data": None,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        """处理未分类的异常（兜底）"""
        logger.error(
            "unhandled_exception",
            error=str(exc),
            traceback=traceback.format_exc(),
            path=str(request.url),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "code": 5000,
                "message": "服务器内部错误",
                "data": None,
            },
        )
