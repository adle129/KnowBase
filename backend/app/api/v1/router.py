"""v1 API 路由聚合。"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.groups import router as groups_router
from app.api.v1.health import router as health_router
from app.api.v1.knowledge_bases import router as kb_router
from app.api.v1.models import router as models_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

# 公开
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])

# 需认证
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(models_router, tags=["models"])
api_router.include_router(kb_router, tags=["knowledge-bases"])
api_router.include_router(groups_router, tags=["groups"])

# 后续: documents, conversations, dashboard, audits
