"""
审计日志 API。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_db_session
from app.models.audit_log import AuditLog
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.dashboard import AuditLogResponse

router = APIRouter(tags=["audits"])


@router.get("/audits", response_model=APIResponse[PaginatedData[AuditLogResponse]])
async def list_audits(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    action: str | None = Query(default=None),
    operator_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    stmt = select(AuditLog)
    cnt = select(func.count(AuditLog.id))

    if action:
        stmt = stmt.where(AuditLog.action == action)
        cnt = cnt.where(AuditLog.action == action)
    if operator_id:
        stmt = stmt.where(AuditLog.operator_id == operator_id)
        cnt = cnt.where(AuditLog.operator_id == operator_id)

    r = await db.execute(cnt)
    total = r.scalar() or 0
    offset = (page - 1) * page_size
    r = await db.execute(
        stmt.order_by(AuditLog.created_at.desc()).offset(offset).limit(page_size)
    )
    logs = r.scalars().all()

    items = [
        AuditLogResponse(
            id=str(l.id), action=l.action,
            operator_id=str(l.operator_id) if l.operator_id else None,
            operator_ip=l.operator_ip,
            target_type=l.target_type, target_id=str(l.target_id) if l.target_id else None,
            detail=l.detail,
            created_at=str(l.created_at) if l.created_at else None,
        )
        for l in logs
    ]
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))
