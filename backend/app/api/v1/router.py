"""
v1 API 路由聚合。

将所有 v1 子模块的路由注册到统一前缀 /api/v1 下。
"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

# 公开路由
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])

# 需认证路由
api_router.include_router(users_router, prefix="/users", tags=["users"])

# 后续模块开发时在此处注册:
# api_router.include_router(kb_router, prefix="/knowledge-bases", tags=["knowledge-bases"])
# api_router.include_router(docs_router, prefix="/documents", tags=["documents"])
# api_router.include_router(conv_router, prefix="/conversations", tags=["conversations"])
# api_router.include_router(models_router, prefix="/models", tags=["models"])
# api_router.include_router(groups_router, prefix="/groups", tags=["groups"])
# api_router.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])
# api_router.include_router(audits_router, prefix="/audits", tags=["audits"])
