"""Alembic 环境配置。

从 .env 加载数据库连接，支持在线迁移和离线生成 SQL。
"""

import os
import sys
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool

# 确保项目根目录在 sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# 加载 .env 文件
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Alembic Config 对象
config = context.config

# 设置日志
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 覆盖数据库 URL（从环境变量而非 alembic.ini）
from app.config import settings

config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# 导入所有模型以注册到 Base.metadata
from app.models.base import Base

# 显式导入所有模型确保被 Base.metadata 发现
import app.models.user  # noqa: E402, F401
import app.models.knowledge_base  # noqa: E402, F401
import app.models.document  # noqa: E402, F401
import app.models.conversation  # noqa: E402, F401
import app.models.model_config  # noqa: E402, F401
import app.models.audit_log  # noqa: E402, F401
import app.models.capacity_alert  # noqa: E402, F401

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式：生成 SQL 脚本而不连接数据库。"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式：连接数据库并执行迁移。"""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
