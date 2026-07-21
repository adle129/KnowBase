#!/bin/bash
# 后端容器启动脚本
#
# 职责:
#   1. 等待依赖服务就绪（Postgres / Redis）— 使用纯 Python 检测
#   2. 执行数据库迁移
#   3. 启动应用进程

set -e

echo "==================================="
echo "  KnowBase Backend Starting..."
echo "  Environment: ${ENVIRONMENT:-dev}"
echo "==================================="

# ---------- 等待 Postgres 就绪 (Python socket 检测) ----------
if [ -n "$POSTGRES_HOST" ]; then
    PG_HOST="${POSTGRES_HOST:-postgres}"
    PG_PORT="${POSTGRES_PORT:-5432}"
    echo "[entrypoint] Waiting for PostgreSQL at ${PG_HOST}:${PG_PORT}..."
    python -c "
import socket, time
while True:
    try:
        s = socket.create_connection(('${PG_HOST}', ${PG_PORT}), timeout=3)
        s.close()
        print('[entrypoint] PostgreSQL is ready.')
        break
    except Exception:
        print('[entrypoint] PostgreSQL not ready, waiting...')
        time.sleep(2)
"
fi

# ---------- 等待 Redis 就绪 (Python socket 检测) ----------
if [ -n "$REDIS_HOST" ]; then
    RD_HOST="${REDIS_HOST:-redis}"
    RD_PORT="${REDIS_PORT:-6379}"
    echo "[entrypoint] Waiting for Redis at ${RD_HOST}:${RD_PORT}..."
    python -c "
import socket, time
while True:
    try:
        s = socket.create_connection(('${RD_HOST}', ${RD_PORT}), timeout=3)
        s.close()
        print('[entrypoint] Redis is ready.')
        break
    except Exception:
        print('[entrypoint] Redis not ready, waiting...')
        time.sleep(2)
"
fi

# ---------- 数据库迁移 ----------
if [ "${ENVIRONMENT:-dev}" != "dev" ]; then
    echo "[entrypoint] Running database migrations..."
    alembic upgrade head
    echo "[entrypoint] Migrations complete."
fi

# ---------- 启动应用 ----------
echo "[entrypoint] Starting application..."
exec "$@"
