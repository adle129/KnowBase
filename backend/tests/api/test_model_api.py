"""测试模型管理 API — 完整权限+重复+生命周期+边界。"""

from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient

from app.models.model_config import ModelConfig
from app.services.auth_service import token_service


def _token(role="super_admin"):
    return token_service.create_access_token("admin-id", "admin", role)


def _user():
    return token_service.create_access_token("user-1", "normal", "user")


def _model(**kw):
    defaults = dict(
        id="m1", name="GPT-4o", category="llm", provider="openai",
        api_base_url="https://api.openai.com/v1", model_name="gpt-4o",
        supported_langs="zh,en", is_default=True, is_enabled=True,
        health_status="healthy", health_fail_count=0, config={}, api_key_enc="enc",
    )
    defaults.update(kw)
    return ModelConfig(**defaults)


# ==================================================================
# 1. 权限矩阵
# ==================================================================

@pytest.mark.asyncio
class TestAuth:
    async def test_list_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/models")).json()["code"] == 4001
    async def test_get_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/models/m1")).json()["code"] == 4001
    async def test_create_401(self, async_client: AsyncClient):
        assert (await async_client.post("/api/v1/models", json={"name":"X","category":"llm","provider":"openai","model_name":"gpt-4"})).json()["code"] == 4001
    async def test_delete_401(self, async_client: AsyncClient):
        assert (await async_client.delete("/api/v1/models/m1")).json()["code"] == 4001
    async def test_test_conn_401(self, async_client: AsyncClient):
        assert (await async_client.post("/api/v1/models/m1/test-connection")).json()["code"] == 4001
    async def test_set_default_401(self, async_client: AsyncClient):
        assert (await async_client.post("/api/v1/models/m1/set-default")).json()["code"] == 4001

    async def test_list_user_403(self, async_client: AsyncClient):
        r = await async_client.get("/api/v1/models", headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_create_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/models", json={"name":"X","category":"llm","provider":"openai","model_name":"gpt-4"},
                          headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003
    async def test_delete_user_403(self, async_client: AsyncClient):
        r = await async_client.delete("/api/v1/models/m1", headers={"Authorization":f"Bearer {_user()}"})
        assert r.json()["code"] == 4003

    async def test_list_admin_ok(self, async_client: AsyncClient):
        with patch("app.services.model_service.ModelService.list_models", return_value=([],0)):
            r = await async_client.get("/api/v1/models", headers={"Authorization":f"Bearer {_token()}"})
        assert r.json()["code"] == 0


# ==================================================================
# 2. 重复创建
# ==================================================================

@pytest.mark.asyncio
class TestDuplicate:
    async def test_create_two_identical_names(self, async_client: AsyncClient):
        """创建两个同名模型 → 第二个应被拒绝或成功取决于是否有唯一约束"""
        t = _token()
        m1 = _model(id="m1", name="Same Name")
        m2 = _model(id="m2", name="Same Name")
        with patch("app.services.model_service.ModelService.create") as mk:
            # 第一个成功
            mk.return_value = m1
            r1 = await async_client.post("/api/v1/models",
                              json={"name":"Same Name","category":"llm","provider":"openai","model_name":"gpt-4"},
                              headers={"Authorization":f"Bearer {t}"})
            assert r1.json()["code"] == 0
            # 第二个 — 当前无唯一约束，service 层应允许（或由 DB 约束拒绝）
            mk.return_value = m2
            r2 = await async_client.post("/api/v1/models",
                              json={"name":"Same Name","category":"llm","provider":"openai","model_name":"gpt-4"},
                              headers={"Authorization":f"Bearer {t}"})
            assert r2.json()["code"] == 0  # 当前不拒绝同名

    async def test_create_two_same_model_name_diff_provider(self, async_client: AsyncClient):
        """不同 provider 但相同 model_name → 允许"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as mk:
            mk.return_value = _model(id="m2", name="Ollama GPT", provider="ollama", model_name="gpt-4")
            r = await async_client.post("/api/v1/models",
                             json={"name":"Ollama GPT","category":"llm","provider":"ollama","model_name":"gpt-4"},
                             headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_create_same_category_two_defaults(self, async_client: AsyncClient):
        """同类别两个默认 → service 自动取消旧默认"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as mk:
            mk.return_value = _model(id="m2", is_default=True)
            r = await async_client.post("/api/v1/models",
                             json={"name":"New Default","category":"llm","provider":"openai","model_name":"gpt-4","is_default":True},
                             headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0


# ==================================================================
# 3. 删除后生命周期
# ==================================================================

@pytest.mark.asyncio
class TestDeleteLifecycle:
    async def test_delete_success_message(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.delete_model", return_value=None):
            r = await async_client.delete("/api/v1/models/m1", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert "已删除" in r.json()["message"]

    async def test_get_after_delete(self, async_client: AsyncClient):
        """删除后 get → 404"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.get("/api/v1/models/m1", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 4004
        assert "不存在" in r.json()["message"]

    async def test_set_default_after_delete(self, async_client: AsyncClient):
        """对已删除模型设默认 → 404"""
        t = _token()
        with patch("app.services.model_service.ModelService.set_default") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.post("/api/v1/models/m1/set-default", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_connection_test_after_delete(self, async_client: AsyncClient):
        """对已删除模型测试连接 → 404"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.post("/api/v1/models/m1/test-connection", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_delete_twice(self, async_client: AsyncClient):
        """删两次 → 第二次404"""
        from app.exceptions import NotFoundError
        t = _token()
        with patch("app.services.model_service.ModelService.delete_model") as m:
            m.side_effect = [None, NotFoundError("模型不存在: m1")]
            r1 = await async_client.delete("/api/v1/models/m1", headers={"Authorization":f"Bearer {t}"})
            assert r1.json()["code"] == 0
            r2 = await async_client.delete("/api/v1/models/m1", headers={"Authorization":f"Bearer {t}"})
            assert r2.json()["code"] == 4004


# ==================================================================
# 4. 模型数量限制
# ==================================================================

@pytest.mark.asyncio
class TestModelLimit:
    async def test_exceeds_limit(self, async_client: AsyncClient):
        """超限 → 4000 + 提示消息"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("每类别最多添加10个模型，当前类别已满")
            r = await async_client.post("/api/v1/models",
                             json={"name":"M","category":"llm","provider":"openai","model_name":"gpt-4"},
                             headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 4000
        assert "上限" in r.json()["message"] or "已满" in r.json()["message"]


# ==================================================================
# 5. 本地模型被删除后行为
# ==================================================================

@pytest.mark.asyncio
class TestLocalModelBehavior:
    async def test_get_local_model_config_returns_from_db(self, async_client: AsyncClient):
        """本地模型文件被删除，但 DB 记录仍在 → get 仍返回200
        （DB 中存储的是配置元数据，与实际模型文件解耦）"""
        t = _token()
        local_model = _model(id="local-1", name="Local BGE", category="embedding",
                             provider="local", api_base_url="http://localhost:11434",
                             model_name="bge-m3")
        with patch("app.services.model_service.ModelService.get_model", return_value=local_model):
            r = await async_client.get("/api/v1/models/local-1", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["provider"] == "local"

    async def test_local_model_connection_test_fails(self, async_client: AsyncClient):
        """本地模型文件被删除/不可达 → test_connection 应返回失败（接口仍200）"""
        t = _token()
        local_model = _model(id="local-1", name="Local BGE", category="llm",
                             provider="local", api_base_url="http://localhost:11434",
                             model_name="bge-m3")
        # TEST_CONNECTION_MAP captures references at import, so mock the map entry directly
        async def _fake_tester(m):
            return (False, "Connection refused (local model not found)", None)
        with patch("app.services.model_service.ModelService.get_model", return_value=local_model), \
             patch.dict("app.api.v1.models.TEST_CONNECTION_MAP", {"llm": _fake_tester}):
            r = await async_client.post("/api/v1/models/local-1/test-connection",
                             headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["success"] is False
        assert "refused" in r.json()["data"]["message"].lower()


# ==================================================================
# 6. 默认模型唯一性
# ==================================================================

@pytest.mark.asyncio
class TestDefaultUniqueness:
    async def test_set_default_auto_unset_old(self, async_client: AsyncClient):
        """设新默认 → 旧默认自动取消"""
        t = _token()
        new_default = _model(id="m2", is_default=True)
        with patch("app.services.model_service.ModelService.set_default", return_value=new_default):
            r = await async_client.post("/api/v1/models/m2/set-default", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["is_default"] is True

    async def test_only_one_default_per_category(self, async_client: AsyncClient):
        """每类别只有一个默认 — 通过 list 验证"""
        t = _token()
        defaults = [
            _model(id="m1", name="LLM-Default", is_default=True),
            _model(id="m2", name="LLM-Other", is_default=False),
        ]
        with patch("app.services.model_service.ModelService.list_models", return_value=(defaults, 2)):
            r = await async_client.get("/api/v1/models?category=llm", headers={"Authorization":f"Bearer {t}"})
        items = r.json()["data"]["items"]
        default_count = sum(1 for i in items if i["is_default"])
        assert default_count <= 1


# ==================================================================
# 7. 全分类覆盖
# ==================================================================

@pytest.mark.asyncio
class TestAllCategories:
    async def test_list_filter_by_category_llm(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=llm", headers={"Authorization":f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "llm"

    async def test_list_filter_by_category_embedding(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=embedding", headers={"Authorization":f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "embedding"

    async def test_list_filter_by_category_reranker(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=reranker", headers={"Authorization":f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "reranker"

    async def test_list_filter_by_category_multimodal(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=multimodal", headers={"Authorization":f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "multimodal"

    async def test_create_all_four_category_models(self, async_client: AsyncClient):
        """四种类别各创建一个 → 全部成功"""
        t = _token()
        for cat in ["llm", "embedding", "reranker", "multimodal"]:
            with patch("app.services.model_service.ModelService.create") as mk:
                mk.return_value = _model(id=f"m-{cat}", category=cat)
                r = await async_client.post("/api/v1/models",
                                  json={"name":f"Model-{cat}","category":cat,"provider":"openai","model_name":"test"},
                                  headers={"Authorization":f"Bearer {t}"})
                assert r.json()["code"] == 0, f"Category {cat} should be creatable"


# ==================================================================
# 8. 更新模型
# ==================================================================

@pytest.mark.asyncio
class TestUpdate:
    async def test_update_name(self, async_client: AsyncClient):
        t = _token()
        updated = _model(name="Renamed")
        with patch("app.services.model_service.ModelService.update_model", return_value=updated):
            r = await async_client.put("/api/v1/models/m1", json={"name":"Renamed"},
                            headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_update_api_key(self, async_client: AsyncClient):
        """更新 API Key"""
        t = _token()
        with patch("app.services.model_service.ModelService.update_model") as m:
            m.return_value = _model()
            r = await async_client.put("/api/v1/models/m1", json={"api_key":"sk-new-key"},
                            headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_update_disabled(self, async_client: AsyncClient):
        """禁用模型"""
        t = _token()
        disabled = _model(is_enabled=False)
        with patch("app.services.model_service.ModelService.update_model", return_value=disabled):
            r = await async_client.put("/api/v1/models/m1", json={"is_enabled":False},
                            headers={"Authorization":f"Bearer {t}"})
        assert r.json()["data"]["is_enabled"] is False

    async def test_update_nonexistent(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.update_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: none")
            r = await async_client.put("/api/v1/models/none", json={"name":"X"},
                            headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 4004


# ==================================================================
# 9. 全字段验证
# ==================================================================

@pytest.mark.asyncio
class TestResponseFields:
    async def test_get_has_health_status(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.get_model", return_value=_model(health_status="unhealthy", health_fail_count=3)):
            r = await async_client.get("/api/v1/models/m1", headers={"Authorization":f"Bearer {t}"})
        d = r.json()["data"]
        assert d["health_status"] == "unhealthy"
        assert d["health_fail_count"] == 3

    async def test_list_shows_all_required_fields(self, async_client: AsyncClient):
        t = _token()
        m = _model()
        with patch("app.services.model_service.ModelService.list_models", return_value=([m], 1)):
            r = await async_client.get("/api/v1/models", headers={"Authorization":f"Bearer {t}"})
        item = r.json()["data"]["items"][0]
        for key in ("id","name","category","provider","model_name","supported_langs",
                    "is_default","is_enabled","health_status","health_fail_count","config"):
            assert key in item, f"Missing field: {key}"

    async def test_get_stats_empty(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.get_usage_stats", return_value=[]):
            r = await async_client.get("/api/v1/models/m1/stats", headers={"Authorization":f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"] == []
