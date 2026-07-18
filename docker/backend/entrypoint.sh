#!/bin/bash
# 后端容器启动脚本
#
# 职责:
#   1. 等待依赖服务就绪（Postgres / Redis）
#   2. 执行数据库迁移
#   3. 启动应用进程
#
# 使用:
#   ENTRYPOINT ["/entrypoint.sh"]
#   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

set -e

echo "==================================="
echo "  KnowBase Backend Starting..."
echo "  Environment: ${ENVIRONMENT:-dev}"
echo "==================================="

# ---------- 等待 Postgres 就绪 ----------
if [ -n "$POSTGRES_HOST" ]; then
    echo "[entrypoint] Waiting for PostgreSQL at ${POSTGRES_HOST}:${POSTGRES_PORT:-5432}..."
    until pg_isready -h "${POSTGRES_HOST}" -p "${POSTGRES_PORT:-5432}" -U "${POSTGRES_USER:-knowbase}" -t 5 > /dev/null 2>&1; do
        echo "[entrypoint] PostgreSQL not ready, waiting..."
        sleep 2
    done
    echo "[entrypoint] PostgreSQL is ready."
fi

# ---------- 等待 Redis 就绪 ----------
if [ -n "$REDIS_HOST" ]; then
    echo "[entrypoint] Waiting for Redis at ${REDIS_HOST}:${REDIS_PORT:-6379}..."
    until redis-cli -h "${REDIS_HOST}" -p "${REDIS_PORT:-6379}" ping > /dev/null 2>&1; do
        echo "[entrypoint] Redis not ready, waiting..."
        sleep 2
    done
    echo "[entrypoint] Redis is ready."
fi

# ---------- 数据库迁移 ----------
if [ "$ENVIRONMENT" != "dev" ]; then
    echo "[entrypoint] Running database migrations..."
    alembic upgrade head
    echo "[entrypoint] Migrations complete."
fi

# ---------- 启动应用 ----------
echo "[entrypoint] Starting application..."
exec "$@"
