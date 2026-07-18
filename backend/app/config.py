"""
全局配置模块。

通过 pydantic-settings 从 .env 文件和环境变量中加载所有配置项，
提供类型安全的 Settings 单例供各模块使用。

使用方式:
    from app.config import settings
    print(settings.APP_NAME)
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用全局配置。

    所有配置项从 .env 文件读取，支持 .env.{ENVIRONMENT} 覆盖。
    Shell 环境变量优先级最高（用于 CI/CD 注入密钥）。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ============================================================
    # 应用基础配置
    # ============================================================
    APP_NAME: str = "KnowBase"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "dev"                 # dev | staging | prod
    DEBUG: bool = True
    LOG_LEVEL: str = "DEBUG"
    SECRET_KEY: str = "change-me-in-production-please"

    # ============================================================
    # 数据库
    # ============================================================
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "knowbase"
    POSTGRES_USER: str = "knowbase"
    POSTGRES_PASSWORD: str = "knowbase"

    @property
    def DATABASE_URL(self) -> str:
        """同步数据库连接 URL（Alembic 迁移使用）"""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def DATABASE_URL_ASYNC(self) -> str:
        """异步数据库连接 URL（SQLAlchemy async 引擎使用）"""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # 连接池配置
    DB_POOL_SIZE: int = 20
    DB_POOL_OVERFLOW: int = 40
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 3600

    # ============================================================
    # Redis
    # ============================================================
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    @property
    def REDIS_URL(self) -> str:
        """Redis 连接 URL"""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # Redis 最大连接数
    REDIS_MAX_CONNECTIONS: int = 50

    # ============================================================
    # Milvus 向量数据库
    # ============================================================
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530
    MILVUS_TEXT_COLLECTION: str = "text_chunks"
    MILVUS_IMAGE_COLLECTION: str = "image_chunks"

    # ============================================================
    # MinIO 对象存储
    # ============================================================
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "knowbase-documents"
    MINIO_SECURE: bool = False

    # ============================================================
    # JWT 认证
    # ============================================================
    JWT_SECRET_KEY: str = "change-me-in-production-jwt-key"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30     # Access Token 有效期
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7         # Refresh Token 有效期

    # ============================================================
    # RAG 检索默认参数
    # ============================================================
    DEFAULT_TOP_K: int = 5
    DEFAULT_SIMILARITY_THRESHOLD: float = 0.65
    DEFAULT_VECTOR_WEIGHT: float = 0.7
    DEFAULT_KEYWORD_WEIGHT: float = 0.3
    RERANKER_TOP_N: int = 3
    RETRIEVAL_CACHE_TTL: int = 3600                # Redis 检索缓存 TTL（秒）

    # ============================================================
    # 分块默认参数
    # ============================================================
    CHUNK_SIZE_ZH: int = 800
    CHUNK_OVERLAP_ZH: int = 100
    CHUNK_SIZE_EN: int = 500
    CHUNK_OVERLAP_EN: int = 50
    MIN_CHUNK_SIZE_ZH: int = 150
    MIN_CHUNK_SIZE_EN: int = 100

    # ============================================================
    # 文档处理
    # ============================================================
    MAX_FILE_SIZE_TEXT_MB: int = 50
    MAX_FILE_SIZE_IMAGE_MB: int = 20
    MAX_KB_STORAGE_GB: int = 10                   # 单知识库存储上限
    MAX_PLATFORM_STORAGE_GB: int = 500            # 平台总存储上限
    DOC_PROCESS_TIMEOUT_SECONDS: int = 600         # 单文档处理超时
    DOC_MAX_RETRY_COUNT: int = 3                   # 处理失败最大重试次数
    RECYCLE_RETENTION_DAYS: int = 30               # 回收站保留天数
    CONVERSATION_RETENTION_DAYS: int = 180         # 对话记录保留天数

    # ============================================================
    # 模型健康检查
    # ============================================================
    MODEL_HEALTH_CHECK_INTERVAL_MINUTES: int = 10
    MODEL_HEALTH_FAIL_THRESHOLD: int = 3           # 连续失败次数阈值

    # ============================================================
    # 容量告警阈值
    # ============================================================
    CAPACITY_ALERT_DISK_WARNING_PERCENT: int = 70
    CAPACITY_ALERT_DISK_CRITICAL_PERCENT: int = 85
    CAPACITY_ALERT_MEMORY_WARNING_PERCENT: int = 80
    CAPACITY_ALERT_MEMORY_CRITICAL_PERCENT: int = 90
    CAPACITY_ALERT_MINIO_WARNING_PERCENT: int = 70
    CAPACITY_ALERT_MINIO_CRITICAL_PERCENT: int = 85
    CAPACITY_ALERT_ERROR_RATE_WARNING: float = 0.01
    CAPACITY_ALERT_ERROR_RATE_CRITICAL: float = 0.05
    CAPACITY_ALERT_FAILED_DOCS_WARNING: int = 10
    CAPACITY_ALERT_FAILED_DOCS_CRITICAL: int = 50
    CAPACITY_METRICS_COLLECT_INTERVAL_MINUTES: int = 5

    # ============================================================
    # 对话
    # ============================================================
    MAX_CONTEXT_ROUNDS: int = 10                   # 最大上下文轮数
    MAX_CONCURRENT_REQUESTS_PER_USER: int = 1      # 单用户同时间最大对话请求

    # ============================================================
    # Celery
    # ============================================================
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    @property
    def celery_broker_url(self) -> str:
        """Celery Broker URL，默认复用 Redis"""
        return self.CELERY_BROKER_URL or f"{self.REDIS_URL}/1"

    @property
    def celery_result_backend(self) -> str:
        """Celery Result Backend，默认复用 Redis"""
        return self.CELERY_RESULT_BACKEND or f"{self.REDIS_URL}/2"

    # ============================================================
    # Embedding
    # ============================================================
    EMBEDDING_LOCAL_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DEVICE: str = "cpu"                  # cpu | cuda
    EMBEDDING_BATCH_SIZE: int = 32

    # ============================================================
    # API Key 加密
    # ============================================================
    API_KEY_ENCRYPTION_KEY: str = "change-me-in-production-fernet-key"

    # ============================================================
    # CORS
    # ============================================================
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        """解析 CORS 域名列表"""
        return [o.strip() for o in self.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    """获取 Settings 单例（带缓存，确保全局唯一实例）"""
    return Settings()


# 全局配置实例
settings = get_settings()
