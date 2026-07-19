"""
v1 API 路由聚合。
将所有 v1 子模块的路由注册到统一前缀 /api/v1 下。
"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.models import router as models_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

# 公开路由
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])

# 需认证路由
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(models_router, tags=["models"])

# 后续模块:
# knowledge_bases, documents, conversations, groups, dashboard, audits
