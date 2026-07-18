"""
Celery 异步任务实例。

提供 Celery 应用实例，用于文档处理和定时任务。
后续模块通过装饰器注册任务。
"""

from celery import Celery

from app.config import settings


def create_celery() -> Celery:
    """创建 Celery 应用实例。

    Returns:
        配置完成的 Celery 应用
    """
    celery_app = Celery(
        "knowbase",
        broker=settings.celery_broker_url,
        backend=settings.celery_result_backend,
    )

    # 默认配置
    celery_app.conf.update(
        # 任务序列化
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",

        # 时区
        timezone="Asia/Shanghai",
        enable_utc=True,

        # 任务结果过期时间
        result_expires=3600,

        # 任务确认模式（任务完成后确认）
        task_acks_late=True,

        # Worker 预取数量
        worker_prefetch_multiplier=1,

        # 定时任务配置（后续由 celery-beat 调度）
        beat_schedule={},

        # 任务追踪（允许在任务开始时标记为 STARTED）
        task_track_started=True,
    )

    return celery_app


# Celery 应用实例
celery_app = create_celery()
