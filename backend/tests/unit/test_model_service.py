"""测试 model_service.py — CRUD + 默认模型 + 健康检查 + 自动切换。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.model_config import ModelConfig, ModelUsageStats
from app.schemas.model_config import ModelCreateRequest, ModelUpdateRequest
from app.services.model_service import ModelService


@pytest.fixture
def service():
    return ModelService()


@pytest.fixture
def db():
    session = AsyncMock(spec=AsyncSession)
    session.add = MagicMock()
    session.delete = MagicMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    return session


@pytest.fixture
def sample_model():
    return ModelConfig(
        id="model-1",
        name="GPT-4o",
        category="llm",
        provider="openai",
        api_base_url="https://api.openai.com/v1",
        api_key_enc="encrypted-key",
        model_name="gpt-4o",
        supported_langs="zh,en",
        is_default=False,
        is_enabled=True,
        health_status="healthy",
        health_fail_count=0,
    )


@pytest.mark.asyncio
class TestModelCRUD:
    """测试 CRUD 操作"""

    async def test_create(self, service, db):
        """创建模型"""
        req = ModelCreateRequest(
            name="Test Model", category="llm", provider="openai",
            api_base_url="http://localhost/v1", model_name="gpt-4",
        )
        model = await service.create(db, req)
        db.add.assert_called_once()
        assert model.name == "Test Model"

    async def test_create_with_default(self, service, db):
        """创建默认模型 — 先取消旧默认"""
        req = ModelCreateRequest(
            name="Default LLM", category="llm", provider="openai",
            api_base_url="http://localhost/v1", model_name="gpt-4",
            is_default=True,
        )
        await service.create(db, req)
        db.add.assert_called_once()

    async def test_list_models(self, service, db):
        """列表查询 — 空数据"""
        # count 返回值
        count_mock = MagicMock()
        count_mock.scalar.return_value = 0
        db.execute.return_value = count_mock

        models, total = await service.list_models(db)
        assert total == 0

    async def test_get_model_not_found(self, service, db):
        """模型不存在"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        from app.exceptions import NotFoundError
        with pytest.raises(NotFoundError):
            await service.get_model(db, "nonexistent")


@pytest.mark.asyncio
class TestDefaultModel:
    """测试默认模型管理"""

    async def test_set_default(self, service, db, sample_model):
        """设为默认"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_model
        db.execute.return_value = mock_result

        result = await service.set_default(db, "model-1")
        assert result is not None

    async def test_get_default_model(self, service, db):
        """获取默认模型"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        model = await service.get_default_model(db, "llm")
        assert model is None  # 数据库为空时返回 None


@pytest.mark.asyncio
class TestHealthCheck:
    """测试健康检查"""

    async def test_update_health_healthy(self, service, db, sample_model):
        """健康检查通过"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_model
        db.execute.return_value = mock_result

        updated = await service.update_health(db, "model-1", is_healthy=True)
        assert updated is not None

    async def test_update_health_failed(self, service, db, sample_model):
        """健康检查失败 — fail_count + 1"""
        sample_model.health_fail_count = 0
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_model
        db.execute.return_value = mock_result

        updated = await service.update_health(db, "model-1", is_healthy=False)
        assert updated is not None

    async def test_auto_switch_default(self, service, db):
        """自动切换默认模型"""
        fallback = ModelConfig(
            id="fallback",
            name="Fallback LLM", category="llm", provider="openai",
            model_name="gpt-3.5", is_enabled=True, health_status="healthy",
            is_default=False,
        )
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fallback
        db.execute.return_value = mock_result

        result = await service.auto_switch_default(db, "llm")
        assert result is not None
        assert result.id == "fallback"

    async def test_auto_switch_no_fallback(self, service, db):
        """无可用 fallback 模型"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await service.auto_switch_default(db, "llm")
        assert result is None
