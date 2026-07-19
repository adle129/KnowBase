"""文档管理 API。"""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_current_admin, get_current_user, get_db_session
from app.schemas.common import APIResponse, PaginatedData
from app.schemas.document import DocumentResponse, RecycleBinItem
from app.services.document_service import doc_service, rb_service

router = APIRouter(tags=["documents"])


# ===== 文档 CRUD =====

@router.get("/knowledge-bases/{kb_id}/documents", response_model=APIResponse[PaginatedData[DocumentResponse]])
async def list_docs(
    kb_id: str, page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user),
):
    docs, total = await doc_service.list_docs(db, kb_id, page, page_size, status)
    items = [DocumentResponse(id=str(d.id), kb_id=str(d.kb_id), filename=d.filename,
                               file_type=d.file_type, file_size_bytes=d.file_size_bytes or 0,
                               language=d.language, chunk_count=d.chunk_count or 0,
                               storage_path=d.storage_path, status=d.status,
                               fail_reason=d.fail_reason, retry_count=d.retry_count or 0,
                               uploaded_by=str(d.uploaded_by) if d.uploaded_by else None,
                               created_at=str(d.created_at) if d.created_at else None,
                               updated_at=str(d.updated_at) if d.updated_at else None)
             for d in docs]
    return APIResponse.ok(PaginatedData(items=items, total=total, page=page, page_size=page_size))


@router.post("/knowledge-bases/{kb_id}/documents/upload", response_model=APIResponse[DocumentResponse])
async def upload_doc(
    kb_id: str, file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    content = await file.read()
    ext = (file.filename or "unknown.txt").rsplit(".", 1)[-1] if "." in (file.filename or "") else "txt"
    doc = await doc_service.upload(db, kb_id, file.filename or "unknown", ext, content, admin["sub"])
    return APIResponse.ok(DocumentResponse(
        id=str(doc.id), kb_id=str(doc.kb_id), filename=doc.filename, file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes or 0, language=doc.language,
        chunk_count=doc.chunk_count or 0, storage_path=doc.storage_path, status=doc.status,
        fail_reason=doc.fail_reason, retry_count=doc.retry_count or 0,
        uploaded_by=str(doc.uploaded_by) if doc.uploaded_by else None,
        created_at=str(doc.created_at) if doc.created_at else None,
        updated_at=str(doc.updated_at) if doc.updated_at else None,
    ))


@router.get("/documents/{doc_id}", response_model=APIResponse[DocumentResponse])
async def get_doc(doc_id: str, db: AsyncSession = Depends(get_db_session), user: dict = Depends(get_current_user)):
    d = await doc_service.get_doc(db, doc_id)
    return APIResponse.ok(DocumentResponse(
        id=str(d.id), kb_id=str(d.kb_id), filename=d.filename, file_type=d.file_type,
        file_size_bytes=d.file_size_bytes or 0, language=d.language,
        chunk_count=d.chunk_count or 0, storage_path=d.storage_path, status=d.status,
        fail_reason=d.fail_reason, retry_count=d.retry_count or 0,
        uploaded_by=str(d.uploaded_by) if d.uploaded_by else None,
        created_at=str(d.created_at) if d.created_at else None,
        updated_at=str(d.updated_at) if d.updated_at else None,
    ))


@router.delete("/documents/{doc_id}", response_model=APIResponse)
async def delete_doc(doc_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin)):
    await doc_service.delete_doc(db, doc_id, admin["sub"])
    return APIResponse.ok(message="文档已移入回收站")


@router.post("/documents/{doc_id}/reprocess", response_model=APIResponse[DocumentResponse])
async def reprocess_doc(doc_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin)):
    d = await doc_service.reprocess(db, doc_id)
    return APIResponse.ok(DocumentResponse(
        id=str(d.id), kb_id=str(d.kb_id), filename=d.filename, file_type=d.file_type,
        file_size_bytes=d.file_size_bytes or 0, language=d.language,
        chunk_count=d.chunk_count or 0, storage_path=d.storage_path, status=d.status,
        fail_reason=d.fail_reason, retry_count=d.retry_count or 0,
    ))


# ===== 回收站 =====

@router.get("/recycle-bin", response_model=APIResponse[PaginatedData[RecycleBinItem]])
async def list_recycle_bin(
    page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin),
):
    items, total = await rb_service.list_items(db, page, page_size)
    resp = [RecycleBinItem(id=str(i.id), document_id=str(i.document_id), kb_id=str(i.kb_id),
                           filename=i.filename, file_size_bytes=i.file_size_bytes,
                           deleted_by=str(i.deleted_by) if i.deleted_by else None,
                           deleted_at=str(i.deleted_at) if i.deleted_at else None,
                           expires_at=str(i.expires_at) if i.expires_at else None)
            for i in items]
    return APIResponse.ok(PaginatedData(items=resp, total=total, page=page, page_size=page_size))


@router.post("/recycle-bin/{item_id}/restore", response_model=APIResponse)
async def restore_doc(item_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin)):
    await rb_service.restore(db, item_id)
    return APIResponse.ok(message="文档已恢复")


@router.delete("/recycle-bin/{item_id}", response_model=APIResponse)
async def permanent_delete(item_id: str, db: AsyncSession = Depends(get_db_session), admin: dict = Depends(get_current_admin)):
    await rb_service.permanent_delete(db, item_id)
    return APIResponse.ok(message="已永久删除")
