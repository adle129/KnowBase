"""
模型健康检查定时任务。

Celery Beat 每 10 分钟调度，检测所有启用模型的连通性，
连续失败 3 次标记为 unhealthy 并自动切换默认模型。
"""

from app.connectors.embedding_adapter import EmbeddingAdapter
from app.connectors.llm_adapter import LLMAdapter
from app.connectors.reranker_adapter import RerankerAdapter
from app.tasks.celery_app import celery_app

# 按类别选择检测器
HEALTH_CHECK_MAP = {
    "llm": LLMAdapter.test_connection,
    "embedding": EmbeddingAdapter.test_connection,
    "reranker": RerankerAdapter.test_connection,
    "multimodal": LLMAdapter.test_connection,
}


@celery_app.task(name="check_all_models_health")
def check_all_models_health():
    """检查所有启用模型的健康状态。

    被 Celery Beat 定时调度（每 MODEL_HEALTH_CHECK_INTERVAL_MINUTES 分钟）。
    每个模型通过异步健康检查任务独立检测。
    """
    import asyncio

    from app.models.model_config import ModelConfig

    async def _run():
        from app.database import async_session_factory

        async with async_session_factory() as db:
            from sqlalchemy import select

            stmt = select(ModelConfig).where(ModelConfig.is_enabled == True)
            result = await db.execute(stmt)
            models = result.scalars().all()

            for model in models:
                await _check_single(db, model)

            await db.commit()

    asyncio.get_event_loop().run_until_complete(_run())
    return f"Checked {len(models) if 'models' in dir() else '?'} models"


async def _check_single(db, model):
    """检测单个模型的健康状态。"""
    from app.services.model_service import model_service

    checker = HEALTH_CHECK_MAP.get(model.category)
    if not checker:
        return

    is_healthy, error_msg, _ = await checker(model)

    if is_healthy:
        await model_service.update_health(db, model.id, is_healthy=True)
    else:
        from app.config import settings

        # 更新失败计数
        updated = await model_service.update_health(
            db, model.id, is_healthy=False, error_msg=error_msg
        )

        # 达到阈值 → 标记 unhealthy + 自动切换
        if updated.health_fail_count >= settings.MODEL_HEALTH_FAIL_THRESHOLD:
            fallback = await model_service.auto_switch_default(db, model.category)
            if fallback:
                import logging

                logger = logging.getLogger(__name__)
                logger.warning(
                    f"模型 {model.name}({model.category}) 不可用，"
                    f"默认模型已切换至 {fallback.name}"
                )
