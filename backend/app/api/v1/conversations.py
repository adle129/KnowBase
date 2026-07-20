"""对话 API。"""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_user, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.conversation import (
    ConversationCreate, ConversationResponse, ConversationUpdate,
)
from app.schemas.message import FeedbackRequest, MessageCreate, MessageResponse
from app.services.conversation_service import conv_service
from app.services.rag_service import rag_service

router = APIRouter(tags=["conversations"])


# ===== 对话 CRUD =====

@router.get("/conversations", response_model=APIResponse[PaginatedData[ConversationResponse]])
async def list_convs(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    keyword: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    convs, total = await conv_service.list_convs(db, user["sub"], page, page_size, keyword)
    items = [ConversationResponse(
        id=str(c.id), user_id=str(c.user_id), title=c.title,
        model_id=str(c.model_id) if c.model_id else None,
        kb_ids=c.kb_ids or [],
        message_count=c.message_count or 0,
        created_at=str(c.created_at) if c.created_at else None,
        updated_at=str(c.updated_at) if c.updated_at else None,
    ) for c in convs]
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))


@router.post("/conversations", response_model=APIResponse[ConversationResponse])
async def create_conv(
    req: ConversationCreate,
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    c = await conv_service.create(db, req, user["sub"])
    return APIResponse.ok(ConversationResponse(
        id=str(c.id), user_id=str(c.user_id), title=c.title,
        model_id=str(c.model_id) if c.model_id else None,
        kb_ids=c.kb_ids or [], message_count=0,
        created_at=str(c.created_at), updated_at=str(c.updated_at),
    ))


@router.get("/conversations/{conv_id}", response_model=APIResponse[ConversationResponse])
async def get_conv(
    conv_id: str, db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    c = await conv_service.get_conv(db, conv_id, user["sub"])
    return APIResponse.ok(ConversationResponse(
        id=str(c.id), user_id=str(c.user_id), title=c.title,
        model_id=str(c.model_id) if c.model_id else None,
        kb_ids=c.kb_ids or [], message_count=c.message_count or 0,
        created_at=str(c.created_at) if c.created_at else None,
        updated_at=str(c.updated_at) if c.updated_at else None,
    ))


@router.put("/conversations/{conv_id}", response_model=APIResponse[ConversationResponse])
async def update_conv(
    conv_id: str, req: ConversationUpdate,
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    c = await conv_service.update_conv(db, conv_id, user["sub"], req)
    return APIResponse.ok(ConversationResponse(
        id=str(c.id), user_id=str(c.user_id), title=c.title,
        model_id=str(c.model_id) if c.model_id else None,
        kb_ids=c.kb_ids or [], message_count=c.message_count or 0,
    ))


@router.delete("/conversations/{conv_id}", response_model=APIResponse)
async def delete_conv(
    conv_id: str, db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    await conv_service.delete_conv(db, conv_id, user["sub"])
    return APIResponse.ok(message="对话已删除")


# ===== 消息 =====

@router.get("/conversations/{conv_id}/messages", response_model=APIResponse[list[MessageResponse]])
async def list_messages(
    conv_id: str, limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    msgs = await conv_service.get_messages(db, conv_id, user["sub"], limit)
    items = [MessageResponse(
        id=str(m.id), conversation_id=str(m.conversation_id), role=m.role, content=m.content,
        sources=m.sources or [], model_id=str(m.model_id) if m.model_id else None,
        token_count=m.token_count, feedback=m.feedback,
        created_at=str(m.created_at) if m.created_at else None,
    ) for m in msgs]
    return APIResponse.ok(items)


@router.post("/conversations/{conv_id}/messages")
async def send_message(
    conv_id: str, req: MessageCreate,
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    """发送消息 — SSE 流式响应。"""
    # 保存用户消息
    await conv_service.add_message(db, conv_id, user["sub"], "user", req.content)

    # 获取对话信息
    conv = await conv_service.get_conv(db, conv_id, user["sub"])

    # 获取历史
    history_msgs = await conv_service.get_context_messages(db, conv_id, user["sub"])
    history = [{"role": m.role, "content": m.content} for m in history_msgs]

    async def _stream():
        full_content = ""
        sources = []
        async for chunk in rag_service.query(
            question=req.content, history=history,
            kb_ids=conv.kb_ids, model_id=conv.model_id,
        ):
            yield chunk

            # 保存完整回复（简化实现）
            if chunk.startswith("event: token"):
                try:
                    import json
                    d = json.loads(chunk.split("data:", 1)[1].strip())
                    full_content += d.get("content", "")
                except Exception:
                    pass
            elif chunk.startswith("event: sources"):
                try:
                    import json
                    d = json.loads(chunk.split("data:", 1)[1].strip())
                    sources = d.get("sources", [])
                except Exception:
                    pass

        # 保存助手消息
        if full_content:
            await conv_service.add_message(
                db, conv_id, user["sub"], "assistant", full_content,
                sources=sources, model_id=conv.model_id,
            )

    return StreamingResponse(_stream(), media_type="text/event-stream")


@router.post(
    "/conversations/{conv_id}/messages/{msg_id}/feedback",
    response_model=APIResponse,
)
async def set_feedback(
    conv_id: str, msg_id: str, req: FeedbackRequest,
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    await conv_service.set_feedback(db, msg_id, conv_id, user["sub"], req.feedback)
    return APIResponse.ok(message="反馈已记录")
