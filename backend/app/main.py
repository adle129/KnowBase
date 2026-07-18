"""
FastAPI 应用入口。

启动、关闭事件管理，路由注册，中间件挂载。
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.api.v1.router import api_router
from app.exceptions import register_exception_handlers
from app.middleware.cors import setup_cors
from app.middleware.rate_limit import RateLimitMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理。

    启动时初始化数据库连接池等资源，
    关闭时优雅释放所有连接。
    """
    # --- 启动事件 ---
    # 后续模块开发时在此处添加:
    #   - 数据库连接池初始化
    #   - Redis 连接池初始化
    #   - MinIO 客户端初始化
    #   - Milvus 连接初始化
    #   - Embedding 模型预热加载
    pass

    yield  # 应用运行期间

    # --- 关闭事件 ---
    # 后续模块开发时在此处添加:
    #   - 关闭数据库连接池
    #   - 关闭 Redis 连接
    #   - 关闭 Milvus 连接
    pass


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例。

    返回:
        配置完成的 FastAPI 应用
    """
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="企业知识库问答系统",
        openapi_url="/api/v1/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # 注册全局异常处理器
    register_exception_handlers(app)

    # 配置 CORS
    setup_cors(app)

    # 注册速率限制中间件
    app.add_middleware(RateLimitMiddleware)

    # 注册 API 路由
    app.include_router(api_router, prefix="/api/v1")

    return app


# 应用实例 — Uvicorn 入口
app = create_app()
