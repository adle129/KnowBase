"""
管理看板服务。

聚合查询各类统计数据供管理员查看。
"""

from datetime import date, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.conversation import Conversation, Message
from app.models.document import Document
from app.models.knowledge_base import KnowledgeBase
from app.models.model_config import ModelConfig, ModelUsageStats
from app.models.user import User


class DashboardService:
    """看板数据服务。"""

    # ===== 概览 =====

    async def get_overview(self, db: AsyncSession) -> dict:
        r = await db.execute(select(func.count(User.id)))
        users = r.scalar() or 0
        r = await db.execute(select(func.count(KnowledgeBase.id)))
        kbs = r.scalar() or 0
        r = await db.execute(
            select(func.count(Document.id)).where(Document.deleted_at == None)
        )
        docs = r.scalar() or 0

        today = date.today()
        r = await db.execute(
            select(func.count(Message.id)).where(
                Message.role == "user", func.date(Message.created_at) == today
            )
        )
        q_today = r.scalar() or 0

        return {
            "total_users": users, "total_kbs": kbs,
            "total_documents": docs, "today_questions": q_today,
        }

    # ===== 7天趋势 =====

    async def get_qa_trends(self, db: AsyncSession, days: int = 7) -> list[dict]:
        items = []
        for i in range(days - 1, -1, -1):
            d = date.today() - timedelta(days=i)
            r = await db.execute(
                select(func.count(Message.id)).where(
                    Message.role == "user", func.date(Message.created_at) == d
                )
            )
            items.append({"date": str(d), "count": r.scalar() or 0})
        return items

    # ===== 知识库分布 =====

    async def get_kb_distribution(self, db: AsyncSession) -> list[dict]:
        r = await db.execute(
            select(func.count(Document.id)).where(Document.deleted_at == None)
        )
        total = r.scalar() or 1  # avoid div zero

        r = await db.execute(
            select(
                KnowledgeBase.name,
                func.count(Document.id).label("cnt"),
            )
            .join(Document, Document.kb_id == KnowledgeBase.id, isouter=True)
            .where(Document.deleted_at == None)
            .group_by(KnowledgeBase.id, KnowledgeBase.name)
            .order_by(text("cnt DESC"))
            .limit(10)
        )
        rows = r.all()
        return [
            {"kb_name": name, "doc_count": cnt, "percentage": round(cnt / total * 100, 1)}
            for name, cnt in rows
        ]

    # ===== 问答质量 =====

    async def get_qa_quality(self, db: AsyncSession) -> dict:
        r = await db.execute(
            select(
                func.count(Message.id).label("total"),
                func.sum(
                    func.cast((Message.feedback == "like"), type_=func.integer())
                ).label("likes"),
                func.sum(
                    func.cast((Message.feedback == "dislike"), type_=func.integer())
                ).label("dislikes"),
            ).where(Message.role == "assistant")
        )
        row = r.one_or_none()
        total = row.total or 0
        likes = row.likes or 0
        dislikes = row.dislikes or 0
        return {
            "total_answers": total,
            "like_count": likes,
            "dislike_count": dislikes,
            "like_rate": round(likes / total * 100, 1) if total > 0 else 0.0,
            "avg_response_ms": 0.0,
        }

    # ===== 高频提问 =====

    async def get_hot_questions(self, db: AsyncSession, limit: int = 20) -> list[dict]:
        return []  # 需要中文分词 + 词频统计，后续实现

    # ===== 模型使用 =====

    async def get_model_usage(self, db: AsyncSession) -> list[dict]:
        r = await db.execute(
            select(ModelConfig.name, ModelConfig.category,
                   func.sum(ModelUsageStats.call_count).label("calls"),
                   func.sum(ModelUsageStats.total_tokens).label("tokens"),
                   func.avg(ModelUsageStats.avg_response_ms).label("avg_ms"),
                   )
            .join(ModelUsageStats, ModelUsageStats.model_id == ModelConfig.id, isouter=True)
            .group_by(ModelConfig.id, ModelConfig.name, ModelConfig.category)
            .order_by(text("calls DESC NULLS LAST"))
            .limit(10)
        )
        return [
            {"model_name": name, "category": cat,
             "call_count": int(calls or 0), "total_tokens": int(tokens or 0),
             "avg_response_ms": round(float(avg_ms or 0), 1)}
            for name, cat, calls, tokens, avg_ms in r.all()
        ]


dashboard_service = DashboardService()
