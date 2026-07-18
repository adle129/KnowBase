"""测试 exceptions.py — 全局异常类。"""

import pytest

from app.exceptions import (
    AppException,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    RateLimitError,
    ServiceUnavailableError,
    ValidationError,
)


class TestAppExceptions:
    """测试应用异常类"""

    def test_base_exception_defaults(self):
        """基类异常默认值"""
        exc = AppException()
        assert exc.code == 5000
        assert exc.status_code == 500
        assert exc.message == "服务器内部错误"

    def test_base_exception_custom(self):
        """基类异常自定义值"""
        exc = AppException(code=5001, message="自定义错误", status_code=502)
        assert exc.code == 5001
        assert exc.status_code == 502
        assert exc.message == "自定义错误"

    def test_not_found_error(self):
        """资源不存在异常"""
        exc = NotFoundError("文档不存在")
        assert exc.code == 4004
        assert exc.status_code == 404

    def test_authentication_error(self):
        """认证失败异常"""
        exc = AuthenticationError()
        assert exc.code == 4001
        assert exc.status_code == 401

    def test_authorization_error(self):
        """权限不足异常"""
        exc = AuthorizationError()
        assert exc.code == 4003
        assert exc.status_code == 403

    def test_validation_error(self):
        """参数校验失败异常"""
        exc = ValidationError("字段'name'不能为空")
        assert exc.code == 4000
        assert exc.status_code == 400

    def test_conflict_error(self):
        """资源冲突异常"""
        exc = ConflictError()
        assert exc.code == 4009
        assert exc.status_code == 409

    def test_service_unavailable_error(self):
        """服务不可用异常"""
        exc = ServiceUnavailableError()
        assert exc.code == 5003
        assert exc.status_code == 503

    def test_rate_limit_error(self):
        """请求频率超限异常"""
        exc = RateLimitError()
        assert exc.code == 4029
        assert exc.status_code == 429
