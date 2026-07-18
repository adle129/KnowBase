"""测试 config.py — 配置加载和属性计算。"""

import os

from app.config import Settings


class TestSettings:
    """测试配置类"""

    def test_default_values(self):
        """默认值测试"""
        settings = Settings()
        assert settings.APP_NAME == "KnowBase"
        assert settings.APP_VERSION == "1.0.0"
        assert settings.POSTGRES_PORT == 5432
        assert settings.REDIS_PORT == 6379
        assert settings.JWT_ALGORITHM == "HS256"

    def test_database_url(self):
        """数据库连接 URL 生成"""
        settings = Settings(
            POSTGRES_USER="testuser",
            POSTGRES_PASSWORD="testpass",
            POSTGRES_HOST="testhost",
            POSTGRES_PORT=5432,
            POSTGRES_DB="testdb",
        )
        url = settings.DATABASE_URL
        assert "testuser" in url
        assert "testpass" in url
        assert "testhost:5432" in url
        assert "testdb" in url

    def test_database_url_async(self):
        """异步数据库连接 URL 生成"""
        settings = Settings(
            POSTGRES_USER="testuser",
            POSTGRES_PASSWORD="testpass",
            POSTGRES_HOST="testhost",
            POSTGRES_PORT=5432,
            POSTGRES_DB="testdb",
        )
        url = settings.DATABASE_URL_ASYNC
        assert "asyncpg" in url

    def test_redis_url_without_password(self):
        """Redis URL 无密码"""
        settings = Settings(REDIS_HOST="localhost", REDIS_PORT=6379, REDIS_PASSWORD="")
        url = settings.REDIS_URL
        assert "redis://localhost:6379/0" == url

    def test_redis_url_with_password(self):
        """Redis URL 有密码"""
        settings = Settings(
            REDIS_HOST="localhost", REDIS_PORT=6379, REDIS_PASSWORD="secret"
        )
        url = settings.REDIS_URL
        assert "redis://:secret@localhost:6379/0" == url

    def test_celery_broker_url(self):
        """Celery Broker URL 自动复用 Redis"""
        settings = Settings(REDIS_HOST="localhost", REDIS_PORT=6379)
        url = settings.celery_broker_url
        assert "/1" in url
        assert "localhost:6379" in url

    def test_cors_list_parsing(self):
        """CORS 域名列表解析"""
        settings = Settings(
            CORS_ALLOWED_ORIGINS="http://a.com, http://b.com, http://c.com"
        )
        origins = settings.cors_allowed_origins_list
        assert len(origins) == 3
        assert "http://a.com" in origins

    def test_environment_override(self):
        """环境变量覆盖测试"""
        os.environ["APP_NAME"] = "TestApp"
        try:
            settings = Settings()
            assert settings.APP_NAME == "TestApp"
        finally:
            del os.environ["APP_NAME"]
