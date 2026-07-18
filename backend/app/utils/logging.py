"""
结构化日志配置。

基于 structlog 输出 JSON 格式日志（生产环境）或彩色控制台日志（开发环境）。
所有模块通过 get_logger(__name__) 获取 logger 实例。
"""

import logging
import sys

import structlog

from app.config import settings


def configure_logging() -> None:
    """配置全局日志系统。

    在应用启动时调用一次，设置 structlog 的处理器链。
    - 生产环境: JSON 格式输出到 stdout
    - 开发环境: 彩色 ConsoleRenderer 输出
    """

    # 设置标准库 logging 的根级别（structlog 会代理到标准库）
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # 共享的时间戳处理器
    timestamper = structlog.processors.TimeStamper(fmt="iso")

    # 共享的调用信息处理器
    processors: list = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        timestamper,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if settings.ENVIRONMENT == "dev" and settings.DEBUG:
        # 开发环境: 彩色控制台输出
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        # 生产/预发布环境: JSON 输出
        processors.append(structlog.processors.JSONRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(sys.stdout),
        cache_logger_on_first_use=True,
    )

    # 配置标准库 logging 的根 logger（第三方库使用）
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)


def get_logger(name: str) -> structlog.BoundLogger:
    """获取指定名称的 structlog logger。

    Args:
        name: 模块名，通常传 __name__

    Returns:
        绑定 name 字段的 structlog logger
    """
    return structlog.get_logger(name)
