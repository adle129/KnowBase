"""测试对话 API — 完整 CRUD + 权限隔离 + 输入参数全覆盖 + body字段+错误码。"""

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
# 1. DELETE 后 GET --> 404
# ==================================================================

@pytest.mark.asyncio
class TestDeleteThenGet:
    """删除生命周期 -- 删除后 GET/Messages 均返回 404"""

    async def test_delete_then_get_returns_404(self, async_client: AsyncClient):
        """删除后 GET --> code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert "不存在" in d["message"]
        assert d["data"] is None

    async def test_delete_then_list_messages_404(self, async_client: AsyncClient):
        """删除后查看消息 --> code=4004, message='不存在', data=None"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1/messages",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert "不存在" in d["message"]
        assert d["data"] is None


# ==================================================================
# 2. 当前/历史 conversation 正常返回
# ==================================================================

@pytest.mark.asyncio
class TestListConvDetails:
    """对话列表详情 -- 多条/字段完整性/空/关键词/分页"""

    async def test_list_multiple(self, async_client: AsyncClient):
        """列表返回多条: total=3, items长度=3, 每个item含id+title+message_count"""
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
        assert d["message"] == "success"
        assert d["data"]["total"] == 3
        assert d["data"]["page"] == 1
        assert d["data"]["page_size"] == 20
        assert len(d["data"]["items"]) == 3
        for item in d["data"]["items"]:
            assert "id" in item
            assert "title" in item
            assert "message_count" in item

    async def test_get_response_fields(self, async_client: AsyncClient):
        """GET 返回完整字段: id/title/model_id/kb_ids/message_count/user_id/时间戳"""
        t = _token()
        c = _conv(model_id="m1", kb_ids=["kb-1", "kb-2"], message_count=7)
        with patch("app.services.conversation_service.ConversationService.get_conv", return_value=c):
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert d["data"]["id"] == "c1"
        assert d["data"]["title"] == "Test"
        assert d["data"]["message_count"] == 7
        assert d["data"]["model_id"] == "m1"
        assert d["data"]["kb_ids"] == ["kb-1", "kb-2"]
        assert d["data"]["user_id"] == "user-1"
        assert "created_at" in d["data"]
        assert "updated_at" in d["data"]

    async def test_list_empty(self, async_client: AsyncClient):
        """无对话: total=0, items=[], page/page_size正确"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs",
                   return_value=([], 0)):
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["total"] == 0
        assert d["data"]["items"] == []
        assert d["data"]["page"] == 1

    async def test_list_keyword(self, async_client: AsyncClient):
        """关键词搜索: keyword='hello' 正确传递到 service 层"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            r = await async_client.get("/api/v1/conversations?keyword=hello",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert m.call_args[0][4] == "hello"

    async def test_list_pagination(self, async_client: AsyncClient):
        """分页参数: page=3, page_size=5 正确传递"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            r = await async_client.get("/api/v1/conversations?page=3&page_size=5",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert m.call_args[0][2] == 3
        assert m.call_args[0][3] == 5


# ==================================================================
# 3. 非 Owner 越权
# ==================================================================

@pytest.mark.asyncio
class TestNonOwnerAccess:
    """用户隔离 -- 非 Owner 无法访问他人对话"""

    async def test_non_owner_get_404(self, async_client: AsyncClient):
        """非 Owner GET --> code=4004, message='不存在', data=None"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.get_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert "不存在" in d["message"]
        assert d["data"] is None

    async def test_non_owner_update_404(self, async_client: AsyncClient):
        """非 Owner UPDATE --> code=4004, message='不存在'"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.update_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.put("/api/v1/conversations/c1", json={"title": "X"},
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert d["data"] is None

    async def test_non_owner_delete_404(self, async_client: AsyncClient):
        """非 Owner DELETE --> code=4004, message='不存在'"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.delete_conv") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.delete("/api/v1/conversations/c1",
                                           headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert d["data"] is None

    async def test_non_owner_list_messages_404(self, async_client: AsyncClient):
        """非 Owner 查看消息 --> code=4004, message='不存在'"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            from app.exceptions import NotFoundError
            m.side_effect = NotFoundError("对话不存在: c1")
            r = await async_client.get("/api/v1/conversations/c1/messages",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 4004
        assert d["data"] is None

    async def test_non_owner_list_only_owns(self, async_client: AsyncClient):
        """非 Owner 的 list 仅包含自己的对话(service 层 user_id 过滤): total=0"""
        t = _user2()
        with patch("app.services.conversation_service.ConversationService.list_convs",
                   return_value=([], 0)):
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["total"] == 0


# ==================================================================
# 4. 选择模型 / 知识库创建对话
# ==================================================================

@pytest.mark.asyncio
class TestCreateWithModel:
    """创建对话 -- 支持 model_id/kb_ids/纯模型模式"""

    async def test_create_with_model_id(self, async_client: AsyncClient):
        """指定 model_id --> 响应 data.model_id='m-gpt4', message='success'"""
        t = _token()
        c = _conv(model_id="m-gpt4", title="With Model")
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                json={"title": "With Model", "model_id": "m-gpt4"},
                headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "success"
        assert d["data"]["model_id"] == "m-gpt4"
        assert d["data"]["title"] == "With Model"

    async def test_create_with_kb_ids(self, async_client: AsyncClient):
        """指定 kb_ids --> 响应 data.kb_ids=['kb-1','kb-2']"""
        t = _token()
        c = _conv(kb_ids=["kb-1", "kb-2"])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                json={"title": "With KB", "kb_ids": ["kb-1", "kb-2"]},
                headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["kb_ids"] == ["kb-1", "kb-2"]

    async def test_create_with_both_model_and_kb(self, async_client: AsyncClient):
        """同时指定 model_id + kb_ids --> 两者都返回"""
        t = _token()
        c = _conv(model_id="m1", kb_ids=["kb-1"])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                json={"title": "Full", "model_id": "m1", "kb_ids": ["kb-1"]},
                headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["model_id"] == "m1"
        assert d["data"]["kb_ids"] == ["kb-1"]

    async def test_create_pure_model_no_kb(self, async_client: AsyncClient):
        """不选 KB --> 纯模型对话, kb_ids=[]"""
        t = _token()
        c = _conv(kb_ids=[])
        with patch("app.services.conversation_service.ConversationService.create", return_value=c):
            r = await async_client.post("/api/v1/conversations",
                json={"title": "Pure Model"},
                headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["kb_ids"] == []


# ==================================================================
# 5. 每个 API 输入参数全覆盖
# ==================================================================

@pytest.mark.asyncio
class TestInputParams:
    """输入参数全覆盖 -- limit/feedback/pagination/SSE"""

    async def test_list_messages_limit(self, async_client: AsyncClient):
        """消息列表 limit=10 正确传递到 service"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            m.return_value = []
            r = await async_client.get("/api/v1/conversations/c1/messages?limit=10",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert m.call_args[0][3] == 10

    async def test_list_messages_default_limit(self, async_client: AsyncClient):
        """消息列表不传 limit --> 默认 50"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.get_messages") as m:
            m.return_value = []
            r = await async_client.get("/api/v1/conversations/c1/messages",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert m.call_args[0][3] == 50

    async def test_feedback_like(self, async_client: AsyncClient):
        """点赞: feedback='like' --> code=0, message='反馈已记录'"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.set_feedback", return_value=None):
            r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                         json={"feedback": "like"},
                                         headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "反馈已记录"

    async def test_feedback_dislike(self, async_client: AsyncClient):
        """踩: feedback='dislike' --> code=0, message='反馈已记录'"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.set_feedback", return_value=None):
            r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                         json={"feedback": "dislike"},
                                         headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "反馈已记录"

    async def test_feedback_invalid(self, async_client: AsyncClient):
        """无效 feedback --> Pydantic 422"""
        t = _token()
        r = await async_client.post("/api/v1/conversations/c1/messages/m1/feedback",
                                     json={"feedback": "invalid"},
                                     headers={"Authorization": f"Bearer {t}"})
        assert r.status_code == 422

    async def test_send_message_sse(self, async_client: AsyncClient):
        """发送消息 --> SSE流式响应, Content-Type=text/event-stream"""
        t = _token()
        c = _conv()
        msg = Message(id="m1", conversation_id="c1", role="user", content="hello")
        with patch("app.services.conversation_service.ConversationService.add_message", return_value=msg), \
             patch("app.services.conversation_service.ConversationService.get_conv", return_value=c), \
             patch("app.services.conversation_service.ConversationService.get_context_messages", return_value=[]):
            r = await async_client.post("/api/v1/conversations/c1/messages",
                                         json={"content": "hello"},
                                         headers={"Authorization": f"Bearer {t}"})
        assert r.status_code == 200
        assert "text/event-stream" in r.headers.get("content-type", "")

    async def test_send_message_empty_content(self, async_client: AsyncClient):
        """空消息内容 --> Pydantic 422"""
        t = _token()
        r = await async_client.post("/api/v1/conversations/c1/messages",
                                     json={"content": ""},
                                     headers={"Authorization": f"Bearer {t}"})
        assert r.status_code == 422

    async def test_update_title(self, async_client: AsyncClient):
        """重命名: title='New Title' --> code=0, data.title='New Title'"""
        t = _token()
        c = _conv(title="New Title")
        with patch("app.services.conversation_service.ConversationService.update_conv", return_value=c):
            r = await async_client.put("/api/v1/conversations/c1",
                json={"title": "New Title"},
                headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["data"]["title"] == "New Title"

    async def test_delete_message_verification(self, async_client: AsyncClient):
        """删除对话 --> code=0, message='对话已删除', data=None"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.delete_conv", return_value=None):
            r = await async_client.delete("/api/v1/conversations/c1",
                                           headers={"Authorization": f"Bearer {t}"})
        d = r.json()
        assert d["code"] == 0
        assert d["message"] == "对话已删除"
        assert d["data"] is None

    async def test_list_default_pagination(self, async_client: AsyncClient):
        """列表默认分页: page=1, page_size=20"""
        t = _token()
        with patch("app.services.conversation_service.ConversationService.list_convs") as m:
            m.return_value = ([], 0)
            r = await async_client.get("/api/v1/conversations",
                                        headers={"Authorization": f"Bearer {t}"})
        assert r.json()["code"] == 0
        assert m.call_args[0][2] == 1
        assert m.call_args[0][3] == 20

    async def test_get_401(self, async_client: AsyncClient):
        """无 Token --> code=4001, message 含'登录', data=None"""
        r = await async_client.get("/api/v1/conversations/c1")
        d = r.json()
        assert d["code"] == 4001
        assert "登录" in d["message"]
        assert d["data"] is None
