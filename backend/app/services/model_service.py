"""
模型管理服务。

提供 ModelConfig CRUD、默认模型管理、健康检查与自动切换。
"""

from datetime import date, datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import ConflictError, NotFoundError
from app.models.model_config import ModelConfig, ModelUsageStats
from app.schemas.model_config import ModelCreateRequest, ModelUpdateRequest
from app.utils.crypto import encrypt_api_key


class ModelService:
    """模型管理服务。"""

    # ---------- CRUD ----------

    async def create(self, db: AsyncSession, req: ModelCreateRequest) -> ModelConfig:
        """添加模型配置。

        Args:
            db: 数据库会话
            req: 创建请求

        Returns:
            创建的 ModelConfig

        Raises:
            ConflictError: 同类别已有默认模型时无法再设默认（先取消旧默认）
        """
        # 加密 API Key
        api_key_enc = encrypt_api_key(req.api_key) if req.api_key else None

        model = ModelConfig(
            name=req.name,
            category=req.category,
            provider=req.provider,
            api_base_url=req.api_base_url,
            api_key_enc=api_key_enc,
            model_name=req.model_name,
            supported_langs=req.supported_langs,
            is_default=req.is_default,
            config=req.config,
        )

        # 如果设为默认，先取消同类别其他默认
        if req.is_default:
            await self._unset_default_in_category(db, req.category)

        db.add(model)
        await db.flush()
        await db.refresh(model)
        return model

    async def list_models(
        self,
        db: AsyncSession,
        category: str | None = None,
        is_enabled: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ModelConfig], int]:
        """分页查询模型列表。"""
        stmt = select(ModelConfig)
        count_stmt = select(func.count(ModelConfig.id))

        if category:
            stmt = stmt.where(ModelConfig.category == category)
            count_stmt = count_stmt.where(ModelConfig.category == category)

        if is_enabled is not None:
            stmt = stmt.where(ModelConfig.is_enabled == is_enabled)
            count_stmt = count_stmt.where(ModelConfig.is_enabled == is_enabled)

        result = await db.execute(count_stmt)
        total = result.scalar() or 0

        offset = (page - 1) * page_size
        stmt = stmt.order_by(ModelConfig.created_at.desc()).offset(offset).limit(page_size)
        result = await db.execute(stmt)
        models = list(result.scalars().all())

        return models, total

    async def get_model(self, db: AsyncSession, model_id: str) -> ModelConfig:
        """获取模型详情。"""
        stmt = select(ModelConfig).where(ModelConfig.id == model_id)
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if not model:
            raise NotFoundError(f"模型不存在: {model_id}")
        return model

    async def update_model(
        self, db: AsyncSession, model_id: str, req: ModelUpdateRequest
    ) -> ModelConfig:
        """更新模型配置。"""
        model = await self.get_model(db, model_id)

        update_data = {}
        if req.name is not None:
            update_data["name"] = req.name
        if req.api_base_url is not None:
            update_data["api_base_url"] = req.api_base_url
        if req.api_key is not None:
            update_data["api_key_enc"] = encrypt_api_key(req.api_key)
        if req.model_name is not None:
            update_data["model_name"] = req.model_name
        if req.supported_langs is not None:
            update_data["supported_langs"] = req.supported_langs
        if req.is_enabled is not None:
            update_data["is_enabled"] = req.is_enabled
        if req.config is not None:
            update_data["config"] = req.config

        if update_data:
            stmt = update(ModelConfig).where(ModelConfig.id == model_id).values(**update_data)
            await db.execute(stmt)
            await db.flush()
            await db.refresh(model)

        return model

    async def delete_model(self, db: AsyncSession, model_id: str) -> None:
        """删除模型配置。"""
        model = await self.get_model(db, model_id)
        await db.delete(model)
        await db.flush()

    # ---------- 默认模型 ----------

    async def set_default(self, db: AsyncSession, model_id: str) -> ModelConfig:
        """设为默认模型。

        自动取消同类别其他模型的默认标记。
        """
        model = await self.get_model(db, model_id)
        await self._unset_default_in_category(db, model.category)

        stmt = (
            update(ModelConfig)
            .where(ModelConfig.id == model_id)
            .values(is_default=True)
        )
        await db.execute(stmt)
        await db.flush()
        await db.refresh(model)
        return model

    async def get_default_model(
        self, db: AsyncSession, category: str
    ) -> ModelConfig | None:
        """获取某类别的默认模型。"""
        stmt = select(ModelConfig).where(
            ModelConfig.category == category,
            ModelConfig.is_default == True,
            ModelConfig.is_enabled == True,
            ModelConfig.health_status != "unhealthy",
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def _unset_default_in_category(self, db: AsyncSession, category: str) -> None:
        """取消某类别所有模型的默认标记。"""
        stmt = (
            update(ModelConfig)
            .where(ModelConfig.category == category, ModelConfig.is_default == True)
            .values(is_default=False)
        )
        await db.execute(stmt)

    # ---------- 健康检查 ----------

    async def update_health(
        self, db: AsyncSession, model_id: str, is_healthy: bool, error_msg: str = ""
    ) -> ModelConfig:
        """更新模型健康状态。"""
        model = await self.get_model(db, model_id)

        if is_healthy:
            stmt = (
                update(ModelConfig)
                .where(ModelConfig.id == model_id)
                .values(
                    health_status="healthy",
                    health_fail_count=0,
                    last_health_check=datetime.now(timezone.utc),
                )
            )
        else:
            new_count = model.health_fail_count + 1
            values = {
                "health_fail_count": new_count,
                "last_health_check": datetime.now(timezone.utc),
            }
            if new_count >= settings.MODEL_HEALTH_FAIL_THRESHOLD:
                values["health_status"] = "unhealthy"
                values["is_default"] = False  # 取消默认标记
            stmt = update(ModelConfig).where(ModelConfig.id == model_id).values(**values)

        await db.execute(stmt)
        await db.flush()
        await db.refresh(model)
        return model

    async def auto_switch_default(self, db: AsyncSession, category: str) -> ModelConfig | None:
        """自动切换默认模型。

        当前默认模型故障时，在同类别找一个健康的模型设为默认。
        """
        stmt = select(ModelConfig).where(
            ModelConfig.category == category,
            ModelConfig.is_enabled == True,
            ModelConfig.health_status == "healthy",
            ModelConfig.is_default == False,
        )
        result = await db.execute(stmt)
        fallback = result.scalar_one_or_none()

        if fallback:
            stmt = (
                update(ModelConfig)
                .where(ModelConfig.id == fallback.id)
                .values(is_default=True)
            )
            await db.execute(stmt)
            await db.flush()
            await db.refresh(fallback)
            return fallback
        return None

    # ---------- 统计 ----------

    async def record_usage(
        self,
        db: AsyncSession,
        model_id: str,
        tokens: int,
        latency_ms: float,
        is_error: bool = False,
    ) -> None:
        """记录模型使用统计。"""
        today = date.today()

        stmt = select(ModelUsageStats).where(
            ModelUsageStats.model_id == model_id, ModelUsageStats.date == today
        )
        result = await db.execute(stmt)
        stats = result.scalar_one_or_none()

        if stats:
            stats.call_count += 1
            stats.total_tokens += tokens
            # 滑动平均响应时间
            n = stats.call_count
            stats.avg_response_ms = (
                stats.avg_response_ms * (n - 1) + latency_ms
            ) / n
            if is_error:
                stats.error_count += 1
        else:
            stats = ModelUsageStats(
                model_id=model_id,
                date=today,
                call_count=1,
                total_tokens=tokens,
                avg_response_ms=latency_ms,
                error_count=1 if is_error else 0,
            )
            db.add(stats)
        await db.flush()

    async def get_usage_stats(
        self, db: AsyncSession, model_id: str, days: int = 30
    ) -> list[ModelUsageStats]:
        """获取模型使用统计。"""
        from datetime import timedelta

        since = date.today() - timedelta(days=days)
        stmt = (
            select(ModelUsageStats)
            .where(ModelUsageStats.model_id == model_id, ModelUsageStats.date >= since)
            .order_by(ModelUsageStats.date.desc())
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())


# 全局服务实例
model_service = ModelService()
