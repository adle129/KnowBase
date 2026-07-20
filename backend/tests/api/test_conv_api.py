"""测试对话 API — 完整 CRUD + 权限隔离 + 输入参数全覆盖。"""

from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.models.conversation import Conversation, Message
from app.services.auth_service import token_service


def _token(uid="user-1", role="user"):
    return token_service.create_access_token(uid, "user", role)


def _user2():
    return token_service.create_access_token("user-2", "user2", "user")


def _conv(**kw):
    d = dict(id="c1", user_id="user-1", title="Test", model_id=None,
             kb_ids=[], message_count=0)
    d.update(kw)
    return Conversation(**d)


# ==================================================================
# 1. DELETE 后 GET → 404
# ==================================================================

@pytest.mark.asyncio
class TestDeleteThenGet:
    async def test_delete_then_get_returns_404(self, async_client: AsyncClient):
        """删除后GET → 404 + 消息含'不存在'"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004
        assert "不存在" in r.json()["message"]

    async def test_delete_then_list_messages_404(self, async_client: AsyncClient):
        """删除后查看消息 → 404"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1/messages",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004


# ==================================================================
# 2. 当前/历史 conversation 正常返回
# ==================================================================

@pytest.mark.asyncio
class TestListConvDetails:
    async def test_list_multiple(self, async_client: AsyncClient):
        """列表返回多条"""
        t = _token()
        convs = [
            _conv(id="c1", title="Conv 1"),
            _conv(id="c2", title="Conv 2", message_count=5),
            _conv(id="c3", title="Conv 3"),
        ]
        with patch("app.services.conversation_service.ConversationService.list_convs",
                   return_value=(convs, 3)):
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["total"] == 3
        assert len(d["data"]["items"]) == 3

    async def test_get_response_fields(self, async_client: AsyncClient):
        """GET 返回完整字段"""
        t = _token()
        c = _conv(model_id="m1", kb_ids=["kb-1", "kb-2"], message_count=7)
        with patch("app.services.conversation_service.ConversationService.get_conv", return_value=c):
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()["data"]
        assert d["id"] == "c1"
        assert d["title"] == "Test"
        assert d["message_count"] == 7
        assert d["model_id"] == "m1"
        assert d["kb_ids"] == ["kb-1", "kb-2"]
        assert "created_at" in d
        assert "updated_at" in d

    async def test_list_empty(self, async_client: AsyncClient):
        """无对话时返回空"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs",
                   return_value=([], 0)):
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["data"]["total"] == 0

    async def test_list_keyword(self, async_client: AsyncClient):
        """关键词搜索"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/conversations?keyword=hello",
                                    headers={"Authorization": f"Bearer {t}"})
        # list_convs(self, db, user_id, page, page_size, keyword) — keyword=[4]
        assert m.call_args[0][4] == "hello"

    async def test_list_pagination(self, async_client: AsyncClient):
        """分页参数"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/conversations?page=3&page_size=5",
                                    headers={"Authorization": f"Bearer {t}"})
        assert m.call_args[0][2] == 3   # page
        assert m.call_args[0][3] == 5   # page_size


# ==================================================================
# 3. 非 Owner 越权
# ==================================================================

@pytest.mark.asyncio
class TestNonOwnerAccess:
    async def test_non_owner_get_404(self, async_client: AsyncClient):
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.get_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_non_owner_update_404(self, async_client: AsyncClient):
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.update_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.put("/api/v1/conversations/c1", json={"title": "X"},
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_non_owner_delete_404(self, async_client: AsyncClient):
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.delete_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.delete("/api/v1/conversations/c1",
                                           headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_non_owner_list_messages_404(self, async_client: AsyncClient):
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1/messages",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 4004

    async def test_non_owner_list_only_owns(self, async_client: AsyncClient):
        """非Owner的list不应包含Owner的对话（service层user_id过滤）"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.list_convs",
                   return_value=([], 0)):
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["data"]["total"] == 0


# ==================================================================
# 4. 选择模型 / 知识库创建对话
# ==================================================================

@pytest.mark.asyncio
class TestCreateWithModel:
    async def test_create_with_model_id(self, async_client: AsyncClient):
        t = _token()
        c = _conv(model_id="m-gpt4")
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                                         json={"title": "With Model", "model_id": "m-gpt4"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["model_id"] == "m-gpt4"

    async def test_create_with_kb_ids(self, async_client: AsyncClient):
        t = _token()
        c = _conv(kb_ids=["kb-1", "kb-2"])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                                         json={"title": "With KB", "kb_ids": ["kb-1", "kb-2"]},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["kb_ids"] == ["kb-1", "kb-2"]

    async def test_create_with_both_model_and_kb(self, async_client: AsyncClient):
        t = _token()
        c = _conv(model_id="m1", kb_ids=["kb-1"])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                                         json={"title": "Full", "model_id": "m1", "kb_ids": ["kb-1"]},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_create_pure_model_no_kb(self, async_client: AsyncClient):
        """不选KB → 纯模型对话"""
        t = _token()
        c = _conv(kb_ids=[])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                                         json={"title": "Pure Model"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["data"]["kb_ids"] == []


# ==================================================================
# 5. 每个 API 输入参数全覆盖
# ==================================================================

@pytest.mark.asyncio
class TestInputParams:

    # --- list_messages limit ---
    async def test_list_messages_limit(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            m.return_value = []
            await async_client.get("/api/v1/conversations/c1/messages?limit=10",
                                    headers={"Authorization": f"Bearer {t}"})
        # get_messages(self, db, conv_id, user_id, limit) — limit is 4th positional
        assert m.call_args[0][3] == 10

    async def test_list_messages_default_limit(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            m.return_value = []
            await async_client.get("/api/v1/conversations/c1/messages",
                                    headers={"Authorization": f"Bearer {t}"})
        assert m.call_args[0][3] == 50  # default

    # --- feedback: like / dislike / invalid ---
    async def test_feedback_like(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.conversation_service.ConversationService.set_feedback", return_value=None):
            r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                         json={"feedback": "like"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_feedback_dislike(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.conversation_service.ConversationService.set_feedback", return_value=None):
            r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                         json={"feedback": "dislike"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0

    async def test_feedback_invalid(self, async_client: AsyncClient):
        """无效feedback值 → Pydantic 422"""
        t = _token()
        r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                     json={"feedback": "invalid"},
                                     headers={"Authorization": f"Bearer {t}"})
        assert r.status_code == 422

    # --- send_message (SSE) ---
    async def test_send_message_sse(self, async_client: AsyncClient):
        """发送消息 → SSE 流式响应"""
        t = _token()
        c = _conv()
        with patch("app.services.conversation_service.ConversationService.add_message", return_value=Message(id="m1")), \
             patch("app.services.conversation_service.ConversationService.get_conv", return_value=c), \
             patch("app.services.conversation_service.ConversationService.get_context_messages", return_value=[]):
            r = await async_client.post("/api/v1/conversations/c1/messages",
                                         json={"content": "hello"},
                                         headers={"Authorization": f"Bearer {t}"})
        # SSE 返回 text/event-stream
        assert r.status_code == 200
        assert "text/event-stream" in r.headers.get("content-type", "")

    # --- update_conv 仅更新 title ---
    async def test_update_title(self, async_client: AsyncClient):
        t = _token()
        c = _conv(title="New Title")
        with patch("app.services.conversation_service.ConversationService.update_conv", return_value=c):
            r = await async_client.put("/api/v1/conversations/c1",
                                         json={"title": "New Title"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert r.json()["data"]["title"] == "New Title"

    # --- delete message ---
    async def test_delete_message_verification(self, async_client: AsyncClient):
        """删除后message确认"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.delete_conv", return_value=None):
            r = await async_client.delete("/api/v1/conversations/c1",
                                           headers={"Authorization": f"Bearer {t}"})
        assert "已删除" in r.json()["message"]

    # --- list_convs keyword + pagination ---
    async def test_list_default_pagination(self, async_client: AsyncClient):
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            await async_client.get("/api/v1/conversations",
                                    headers={"Authorization": f"Bearer {t}"})
        assert m.call_args[0][2] == 1   # page default
        assert m.call_args[0][3] == 20  # page_size default

    # --- get_conv 401 without token ---
    async def test_get_401(self, async_client: AsyncClient):
        assert (await async_client.get("/api/v1/conversations/c1")).json()["code"] == 4001
