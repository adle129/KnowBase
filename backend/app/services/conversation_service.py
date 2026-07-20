"""对话管理服务。"""

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import NotFoundError
from app.models.conversation import Conversation, Message
from app.schemas.conversation import ConversationCreate, ConversationUpdate
from app.schemas.message import MessageCreate


class ConversationService:
    async def create(self, db: AsyncSession, req: ConversationCreate, user_id: str) -> Conversation:
        conv = Conversation(
            user_id=user_id, title=req.title[:512],
            model_id=req.model_id, kb_ids=req.kb_ids,
        )
        db.add(conv)
        await db.flush()
        await db.refresh(conv)
        return conv

    async def list_convs(
        self, db: AsyncSession, user_id: str,
        page: int = 1, page_size: int = 20, keyword: str | None = None,
    ) -> tuple[list[Conversation], int]:
        stmt = select(Conversation).where(Conversation.user_id == user_id)
        cnt = select(func.count(Conversation.id)).where(Conversation.user_id == user_id)
        if keyword:
            pat = f"%{keyword}%"
            stmt = stmt.where(Conversation.title.ilike(pat))
            cnt = cnt.where(Conversation.title.ilike(pat))
        r = await db.execute(cnt)
        total = r.scalar() or 0
        offset = (page - 1) * page_size
        r = await db.execute(
            stmt.order_by(Conversation.updated_at.desc()).offset(offset).limit(page_size)
        )
        return list(r.scalars().all()), total

    async def get_conv(self, db: AsyncSession, conv_id: str, user_id: str) -> Conversation:
        r = await db.execute(
            select(Conversation).where(
                Conversation.id == conv_id, Conversation.user_id == user_id
            )
        )
        c = r.scalar_one_or_none()
        if not c:
            raise NotFoundError(f"对话不存在: {conv_id}")
        return c

    async def update_conv(self, db: AsyncSession, conv_id: str, user_id: str, req: ConversationUpdate) -> Conversation:
        c = await self.get_conv(db, conv_id, user_id)
        if req.title is not None:
            c.title = req.title[:512]
        await db.flush()
        await db.refresh(c)
        return c

    async def delete_conv(self, db: AsyncSession, conv_id: str, user_id: str) -> None:
        c = await self.get_conv(db, conv_id, user_id)
        await db.delete(c)
        await db.flush()

    async def add_message(
        self, db: AsyncSession, conv_id: str, user_id: str, role: str, content: str,
        sources: list[dict] | None = None, model_id: str | None = None,
        token_count: int | None = None,
    ) -> Message:
        c = await self.get_conv(db, conv_id, user_id)
        msg = Message(
            conversation_id=conv_id, role=role, content=content,
            sources=sources or [], model_id=model_id, token_count=token_count,
        )
        db.add(msg)
        c.message_count = (c.message_count or 0) + 1
        await db.flush()
        await db.refresh(msg)
        return msg

    async def get_messages(
        self, db: AsyncSession, conv_id: str, user_id: str,
        limit: int = 50,
    ) -> list[Message]:
        await self.get_conv(db, conv_id, user_id)
        r = await db.execute(
            select(Message).where(Message.conversation_id == conv_id)
            .order_by(Message.created_at.desc()).limit(limit)
        )
        return list(r.scalars().all())

    async def get_context_messages(
        self, db: AsyncSession, conv_id: str, user_id: str, rounds: int = 10,
    ) -> list[Message]:
        """获取最近 N 轮上下文（用于构建 LLM messages）。"""
        await self.get_conv(db, conv_id, user_id)
        r = await db.execute(
            select(Message).where(Message.conversation_id == conv_id)
            .order_by(Message.created_at.desc()).limit(rounds * 2)
        )
        return list(reversed(r.scalars().all()))

    async def set_feedback(
        self, db: AsyncSession, msg_id: str, conv_id: str, user_id: str, feedback: str,
    ) -> None:
        await self.get_conv(db, conv_id, user_id)
        r = await db.execute(
            select(Message).where(Message.id == msg_id, Message.conversation_id == conv_id)
        )
        msg = r.scalar_one_or_none()
        if not msg:
            raise NotFoundError(f"消息不存在: {msg_id}")
        msg.feedback = feedback
        await db.flush()


conv_service = ConversationService()
