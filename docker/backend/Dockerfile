# 后端 Dockerfile — 多阶段构建（dev / prod 共用）
#
# 构建示例:
#   docker build -f docker/backend/Dockerfile -t knowbase-backend .
#   docker build -f docker/backend/Dockerfile --build-arg ENV=prod -t knowbase-backend:prod .

# ============ Stage 1: 基础系统依赖 ============
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖（OpenCV/PaddleOCR 后续需要 libgl1, libgomp1）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先复制依赖文件，利用 Docker 缓存层
COPY backend/pyproject.toml ./

# ============ Stage 2a: 安装依赖（开发） ============
FROM base AS deps-dev
RUN pip install -e ".[dev]"

# ============ Stage 2b: 安装依赖（生产） ============
FROM base AS deps-prod
RUN pip install .

# ============ Stage 3: 最终镜像 ============
FROM base AS final

ARG ENV=dev
ENV ENVIRONMENT=${ENV}
ENV PYTHONPATH=/app

# 复制依赖
COPY --from=deps-dev /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages

# 复制应用代码
COPY backend/ .

# 复制启动脚本
COPY docker/backend/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
