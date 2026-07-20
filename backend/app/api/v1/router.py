"""v1 API 路由聚合。"""

from fastapi import APIRouter

from app.api.v1.audits import router as audits_router
from app.api.v1.auth import router as auth_router
from app.api.v1.conversations import router as conv_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.documents import router as docs_router
from app.api.v1.groups import router as groups_router
from app.api.v1.health import router as health_router
from app.api.v1.knowledge_bases import router as kb_router
from app.api.v1.models import router as models_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(models_router, tags=["models"])
api_router.include_router(kb_router, tags=["knowledge-bases"])
api_router.include_router(groups_router, tags=["groups"])
api_router.include_router(docs_router, tags=["documents"])
api_router.include_router(conv_router, tags=["conversations"])
api_router.include_router(dashboard_router, tags=["dashboard"])
api_router.include_router(audits_router, tags=["audits"])
