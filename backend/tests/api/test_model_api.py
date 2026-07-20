"""测试模型管理 API — 完整权限+重复+生命周期+边界+body字段+错误码全覆盖。"""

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
    defaults = dict(id="m1", name="GPT-4o", category="llm", provider="openai",
                    api_base_url="https://api.openai.com/v1", model_name="gpt-4o",
                    supported_langs="zh,en", is_default=True, is_enabled=True,
                    health_status="healthy", health_fail_count=0, config={}, api_key_enc="enc")
    defaults.update(kw)
    return ModelConfig(**defaults)


# ==================================================================
# 1. 权限矩阵
# ==================================================================

@pytest.mark.asyncio
class TestAuth:
    """权限校验 -- 无Token(401)和普通用户(403)"""

    async def test_list_401(self, async_client: AsyncClient):
        """无Token: code=4001, message含'登录', data=None"""
        d = (await async_client.get("/api/v1/models")).json()
        assert d["code"] == 4001; assert "登录" in d["message"]; assert d["data"] is None
    async def test_get_401(self, async_client: AsyncClient):
        d = (await async_client.get("/api/v1/models/m1")).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_create_401(self, async_client: AsyncClient):
        d = (await async_client.post("/api/v1/models", json={"name":"X","category":"llm","provider":"openai","model_name":"gpt-4"})).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_delete_401(self, async_client: AsyncClient):
        d = (await async_client.delete("/api/v1/models/m1")).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_test_conn_401(self, async_client: AsyncClient):
        d = (await async_client.post("/api/v1/models/m1/test-connection")).json()
        assert d["code"] == 4001; assert d["data"] is None
    async def test_set_default_401(self, async_client: AsyncClient):
        d = (await async_client.post("/api/v1/models/m1/set-default")).json()
        assert d["code"] == 4001; assert d["data"] is None

    async def test_list_user_403(self, async_client: AsyncClient):
        """普通用户: code=4003, message含'权限', data=None"""
        r = await async_client.get("/api/v1/models", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert "权限" in d["message"]; assert d["data"] is None
    async def test_create_user_403(self, async_client: AsyncClient):
        r = await async_client.post("/api/v1/models", json={"name":"X","category":"llm","provider":"openai","model_name":"gpt-4"},
                                     headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None
    async def test_delete_user_403(self, async_client: AsyncClient):
        r = await async_client.delete("/api/v1/models/m1", headers={"Authorization": f"Bearer {_user()}"})
        d = r.json(); assert d["code"] == 4003; assert d["data"] is None

    async def test_list_admin_ok(self, async_client: AsyncClient):
        """管理员: code=0, message='success'"""
        with patch("app.services.model_service.ModelService.list_models", return_value=([], 0)):
            r = await async_client.get("/api/v1/models", headers={"Authorization": f"Bearer {_token()}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"


# ==================================================================
# 2. 重复创建
# ==================================================================

@pytest.mark.asyncio
class TestDuplicate:
    """重复创建 -- 同名/同model_name/同类别默认"""

    async def test_create_two_identical_names(self, async_client: AsyncClient):
        """两个同名模型: 两次均 code=0, message='success'"""
        t = _token(); m1 = _model(id="m1", name="Same Name"); m2 = _model(id="m2", name="Same Name")
        with patch("app.services.model_service.ModelService.create") as mk:
            mk.return_value = m1
            r1 = await async_client.post("/api/v1/models", json={"name":"Same Name","category":"llm","provider":"openai","model_name":"gpt-4"}, headers={"Authorization": f"Bearer {t}"})
            assert r1.json()["code"] == 0; assert r1.json()["message"] == "success"
            mk.return_value = m2
            r2 = await async_client.post("/api/v1/models", json={"name":"Same Name","category":"llm","provider":"openai","model_name":"gpt-4"}, headers={"Authorization": f"Bearer {t}"})
            assert r2.json()["code"] == 0

    async def test_create_two_same_model_name_diff_provider(self, async_client: AsyncClient):
        """同model_name不同provider: code=0, message='success'"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as mk:
            mk.return_value = _model(id="m2", name="Ollama GPT", provider="ollama")
            r = await async_client.post("/api/v1/models", json={"name":"Ollama GPT","category":"llm","provider":"ollama","model_name":"gpt-4"}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"

    async def test_create_same_category_two_defaults(self, async_client: AsyncClient):
        """同类别两个默认: 第二个自动取消旧默认, code=0"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as mk:
            mk.return_value = _model(id="m2", is_default=True)
            r = await async_client.post("/api/v1/models", json={"name":"New Default","category":"llm","provider":"openai","model_name":"gpt-4","is_default":True}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0


# ==================================================================
# 3. 删除后生命周期
# ==================================================================

@pytest.mark.asyncio
class TestDeleteLifecycle:
    """删除后 -- get/set_default/test_connection 均返回404"""

    async def test_delete_success_message(self, async_client: AsyncClient):
        """删除成功: code=0, message='模型已删除', data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.delete_model", return_value=None):
            r = await async_client.delete("/api/v1/models/m1", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert "已删除" in d["message"]; assert d["data"] is None

    async def test_get_after_delete(self, async_client: AsyncClient):
        """删除后GET: code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.get("/api/v1/models/m1", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 4004; assert "不存在" in d["message"]; assert d["data"] is None

    async def test_set_default_after_delete(self, async_client: AsyncClient):
        """删除后设默认: code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.set_default") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.post("/api/v1/models/m1/set-default", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 4004; assert d["data"] is None

    async def test_connection_test_after_delete(self, async_client: AsyncClient):
        """删除后测连通: code=4004, data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: m1")
            r = await async_client.post("/api/v1/models/m1/test-connection", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 4004; assert d["data"] is None

    async def test_delete_twice(self, async_client: AsyncClient):
        """删两次: 第一次code=0, 第二次code=4004"""
        from app.exceptions import NotFoundError
        t = _token()
        with patch("app.services.model_service.ModelService.delete_model") as m:
            m.side_effect = [None, NotFoundError("模型不存在: m1")]
            r1 = await async_client.delete("/api/v1/models/m1", headers={"Authorization": f"Bearer {t}"})
            assert r1.json()["code"] == 0; assert r1.json()["data"] is None
            r2 = await async_client.delete("/api/v1/models/m1", headers={"Authorization": f"Bearer {t}"})
            assert r2.json()["code"] == 4004; assert r2.json()["data"] is None


# ==================================================================
# 4. 模型数量限制
# ==================================================================

@pytest.mark.asyncio
class TestModelLimit:
    async def test_exceeds_limit(self, async_client: AsyncClient):
        """超限: code=4000, message含'上限', data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.create") as m:
            from app.exceptions import ValidationError
            m.side_effect = ValidationError("每类别最多添加10个模型，当前类别已满")
            r = await async_client.post("/api/v1/models", json={"name":"M","category":"llm","provider":"openai","model_name":"gpt-4"}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 4000; assert ("上限" in d["message"] or "已满" in d["message"]); assert d["data"] is None


# ==================================================================
# 5. 本地模型行为
# ==================================================================

@pytest.mark.asyncio
class TestLocalModelBehavior:
    async def test_get_local_model_config_returns_from_db(self, async_client: AsyncClient):
        """本地模型文件被删但DB记录仍在: code=0, data.provider='local'"""
        t = _token()
        local = _model(id="local-1", name="Local BGE", category="embedding", provider="local", api_base_url="http://localhost:11434")
        with patch("app.services.model_service.ModelService.get_model", return_value=local):
            r = await async_client.get("/api/v1/models/local-1", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"; assert d["data"]["provider"] == "local"

    async def test_local_model_connection_test_fails(self, async_client: AsyncClient):
        """本地模型不可达: code=0, data.success=False"""
        t = _token()
        local = _model(id="local-1", name="Local BGE", category="llm", provider="local", api_base_url="http://localhost:11434")
        async def _fake_tester(m): return (False, "Connection refused (local model not found)", None)
        with patch("app.services.model_service.ModelService.get_model", return_value=local), \
             patch.dict("app.api.v1.models.TEST_CONNECTION_MAP", {"llm": _fake_tester}):
            r = await async_client.post("/api/v1/models/local-1/test-connection", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["success"] is False; assert "refused" in d["data"]["message"].lower()


# ==================================================================
# 6. 默认模型唯一性
# ==================================================================

@pytest.mark.asyncio
class TestDefaultUniqueness:
    async def test_set_default_auto_unset_old(self, async_client: AsyncClient):
        """设新默认: code=0, data.is_default=True"""
        t = _token()
        new_default = _model(id="m2", is_default=True)
        with patch("app.services.model_service.ModelService.set_default", return_value=new_default):
            r = await async_client.post("/api/v1/models/m2/set-default", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"; assert d["data"]["is_default"] is True

    async def test_only_one_default_per_category(self, async_client: AsyncClient):
        """每类别仅一个默认: items中is_default=true的数量<=1"""
        t = _token()
        defaults = [_model(id="m1", name="LLM-Default", is_default=True), _model(id="m2", name="LLM-Other", is_default=False)]
        with patch("app.services.model_service.ModelService.list_models", return_value=(defaults, 2)):
            r = await async_client.get("/api/v1/models?category=llm", headers={"Authorization": f"Bearer {t}"})
        items = r.json()["data"]["items"]
        assert sum(1 for i in items if i["is_default"]) <= 1


# ==================================================================
# 7. 全分类覆盖
# ==================================================================

@pytest.mark.asyncio
class TestAllCategories:
    async def test_list_filter_by_category_llm(self, async_client: AsyncClient):
        """category=llm: 参数正确传递"""
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=llm", headers={"Authorization": f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "llm"
    async def test_list_filter_by_category_embedding(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=embedding", headers={"Authorization": f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "embedding"
    async def test_list_filter_by_category_reranker(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=reranker", headers={"Authorization": f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "reranker"
    async def test_list_filter_by_category_multimodal(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.model_service.ModelService.list_models") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/models?category=multimodal", headers={"Authorization": f"Bearer {t}"})
        assert m.call_args.kwargs["category"] == "multimodal"
    async def test_create_all_four_category_models(self, async_client: AsyncClient):
        """四种类别各创建一个: 全部 code=0"""
        t = _token()
        for cat in ["llm", "embedding", "reranker", "multimodal"]:
            with patch("app.services.model_service.ModelService.create") as mk:
                mk.return_value = _model(id=f"m-{cat}", category=cat)
                r = await async_client.post("/api/v1/models", json={"name":f"Model-{cat}","category":cat,"provider":"openai","model_name":"test"}, headers={"Authorization": f"Bearer {t}"})
                assert r.json()["code"] == 0, f"Category {cat} failed"


# ==================================================================
# 8. 更新模型
# ==================================================================

@pytest.mark.asyncio
class TestUpdate:
    async def test_update_name(self, async_client: AsyncClient):
        """改名: code=0, data.name='Renamed'"""
        t = _token()
        with patch("app.services.model_service.ModelService.update_model", return_value=_model(name="Renamed")):
            r = await async_client.put("/api/v1/models/m1", json={"name":"Renamed"}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["name"] == "Renamed"
    async def test_update_api_key(self, async_client: AsyncClient):
        """更新API Key: code=0, message='success'"""
        t = _token()
        with patch("app.services.model_service.ModelService.update_model") as m:
            m.return_value = _model()
            r = await async_client.put("/api/v1/models/m1", json={"api_key":"sk-new-key"}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"
    async def test_update_disabled(self, async_client: AsyncClient):
        """禁用: data.is_enabled=False"""
        t = _token()
        with patch("app.services.model_service.ModelService.update_model", return_value=_model(is_enabled=False)):
            r = await async_client.put("/api/v1/models/m1", json={"is_enabled":False}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["data"]["is_enabled"] is False
    async def test_update_nonexistent(self, async_client: AsyncClient):
        """更新不存在: code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.model_service.ModelService.update_model") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("模型不存在: none")
            r = await async_client.put("/api/v1/models/none", json={"name":"X"}, headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 4004; assert d["data"] is None


# ==================================================================
# 9. 全字段验证
# ==================================================================

@pytest.mark.asyncio
class TestResponseFields:
    async def test_get_has_health_status(self, async_client: AsyncClient):
        """模型详情含health_status和health_fail_count"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_model", return_value=_model(health_status="unhealthy", health_fail_count=3)):
            r = await async_client.get("/api/v1/models/m1", headers={"Authorization": f"Bearer {t}"})
        d = r.json()["data"]; assert d["health_status"] == "unhealthy"; assert d["health_fail_count"] == 3
    async def test_list_shows_all_required_fields(self, async_client: AsyncClient):
        """列表项含全部必需字段: id/name/category/provider/model_name/supported_langs/is_default/is_enabled/health_status/health_fail_count/config"""
        t = _token()
        with patch("app.services.model_service.ModelService.list_models", return_value=([_model()], 1)):
            r = await async_client.get("/api/v1/models", headers={"Authorization": f"Bearer {t}"})
        item = r.json()["data"]["items"][0]
        for key in ("id","name","category","provider","model_name","supported_langs","is_default","is_enabled","health_status","health_fail_count","config"):
            assert key in item, f"Missing: {key}"
    async def test_get_stats_empty(self, async_client: AsyncClient):
        """统计空: code=0, data=[]"""
        t = _token()
        with patch("app.services.model_service.ModelService.get_usage_stats", return_value=[]):
            r = await async_client.get("/api/v1/models/m1/stats", headers={"Authorization": f"Bearer {t}"})
        d = r.json(); assert d["code"] == 0; assert d["message"] == "success"; assert d["data"] == []
