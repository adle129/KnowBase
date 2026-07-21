# KnowBase — 企业知识库问答系统

基于 RAG（检索增强生成）技术的企业内部知识库问答平台，支持中英文文档的智能检索与对话。

---

## 目录

- [快速开始](#快速开始)
- [系统架构](#系统架构)
- [环境配置](#环境配置)
- [开发指南](#开发指南)
- [测试](#测试)
- [调试](#调试)
- [运维操作](#运维操作)
- [API 文档](#api-文档)
- [项目结构](#项目结构)

---

## 快速开始

### 前置要求

- **Docker** ≥ 24.x + **Docker Compose** ≥ v2.20
- **Python** ≥ 3.11（本地开发）
- **Node.js** ≥ 20.x（前端开发）

### 一键启动（开发环境）

**macOS / Linux / Git Bash:**

```bash
# 1. 克隆项目
git clone https://github.com/adle129/KnowBase.git
cd KnowBase

# 2. 配置环境变量（使用默认开发配置即可）
cp .env.example .env.dev

# 3. 启动全部服务（约 3-5 分钟首次启动）
make dev
```

**Windows PowerShell（无需 make）:**

```powershell
# 1. 克隆项目
git clone https://github.com/adle129/KnowBase.git
cd KnowBase

# 2. 配置环境变量
cp .env.example .env.dev

# 3. 启动全部服务
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

启动后访问：

| 服务 | 地址 | 说明 |
|------|------|------|
| **前端界面** | [http://localhost:3000](http://localhost:3000) | React SPA（Vite dev server） |
| **后端 API** | [http://localhost:8000](http://localhost:8000) | FastAPI |
| **API 文档** | [http://localhost:8000/docs](http://localhost:8000/docs) | Swagger UI（自动生成） |
| **MinIO 控制台** | [http://localhost:9001](http://localhost:9001) | 对象存储管理 |
| **Milvus 监控** | [http://localhost:9091](http://localhost:9091) | 向量数据库监控 |

### 一键启动（生产环境）

```bash
# 1. 配置生产环境变量
cp .env.example .env.prod
# 编辑 .env.prod — 填入真实的密钥和密码

# 2. 启动生产环境
make prod
```

---

## 系统架构

```
                         ┌──────────────────┐
                         │   Nginx (:80)    │
                         │  反向代理 + 静态   │
                         └────────┬─────────┘
                    ┌─────────────┼─────────────┐
                    │             │             │
              ┌─────▼────┐  ┌────▼────┐  ┌─────▼──────┐
              │ Frontend │  │ Backend │  │  MinIO     │
              │  React   │  │ FastAPI │  │ 对象存储    │
              │  :3000   │  │  :8000  │  │ :9000      │
              └──────────┘  └───┬──┬──┘  └────────────┘
                               │  │
                    ┌──────────┘  └──────────┐
                    │                        │
             ┌──────▼──────┐         ┌──────▼──────┐
             │ PostgreSQL  │         │    Redis    │
             │    :5432    │         │    :6379    │
             └─────────────┘         └─────────────┘
                    │
             ┌──────▼──────┐
             │   Milvus    │
             │   :19530    │
             └──────┬──────┘
                    │
             ┌──────▼──────┐
             │    etcd     │
             │   :2379     │
             └─────────────┘
```

**核心组件：**

| 组件 | 技术 | 用途 |
|------|------|------|
| 后端 | Python 3.11 / FastAPI | REST API + SSE 流式对话 |
| 前端 | React 18 / TypeScript / Ant Design 5 | Web 管理界面 + 对话界面 |
| 数据库 | PostgreSQL 15 | 用户/知识库/文档/对话持久化 |
| 向量库 | Milvus 2.4 | 文本/图片向量存储与检索 |
| 缓存 | Redis 7 | 会话管理 + 检索缓存 + Celery Broker |
| 存储 | MinIO | 文档文件对象存储 |
| 队列 | Celery | 异步文档处理 + 定时健康检查 |
| 代理 | Nginx | 反向代理 + 静态资源 + SSE 长连接 |

---

## 环境配置

### 环境变量文件

```bash
.env              # 基础模板（提交到 Git）
.env.dev          # 开发环境覆盖（提交到 Git，内网安全）
.env.example      # 无密钥参考模板
.env.staging      # 预发布环境（不提交）
.env.prod         # 生产环境（不提交）
```

### 关键配置项

```bash
# 数据库
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=knowbase
POSTGRES_USER=knowbase
POSTGRES_PASSWORD=<your-password>

# JWT 认证（生产环境必须修改）
JWT_SECRET_KEY=<generate-a-64-char-random-key>
API_KEY_ENCRYPTION_KEY=<generate-a-fernet-key>

# 向量数据库
MILVUS_HOST=milvus
MILVUS_PORT=19530

# 文档处理
MAX_FILE_SIZE_TEXT_MB=50      # 文本文件上限
MAX_FILE_SIZE_IMAGE_MB=20     # 图片文件上限
MAX_KB_STORAGE_GB=10          # 单知识库存储上限
MAX_PLATFORM_STORAGE_GB=500   # 平台总存储上限

# RAG 检索参数
DEFAULT_TOP_K=5
DEFAULT_SIMILARITY_THRESHOLD=0.65
DEFAULT_VECTOR_WEIGHT=0.7     # RRF 向量权重
DEFAULT_KEYWORD_WEIGHT=0.3    # RRF 关键词权重

# 容量告警
CAPACITY_ALERT_DISK_WARNING_PERCENT=70
CAPACITY_ALERT_DISK_CRITICAL_PERCENT=85
```

---

### make vs Docker Compose 直调

`make` 是 Linux/macOS 构建工具，Windows 下默认不可用。**所有 `make xxx` 命令都有等价的 `docker compose` 命令：**

```powershell
# Windows PowerShell — 使用 docker compose 直调
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build   # make dev
docker compose -f docker-compose.yml -f docker-compose.dev.yml down            # make dev-down
docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f         # make dev-logs
docker compose -f docker-compose.yml -f docker-compose.dev.yml restart backend # make dev-restart
docker compose exec backend bash                                               # 进入容器
docker compose exec postgres psql -U knowbase                                   # 进入数据库
docker compose exec backend alembic upgrade head                                 # make migrate
```

> 如果你的终端支持 `make`（Git Bash / WSL / macOS / Linux），推荐使用 `make dev` 等简写。

## 开发指南

### 仅启动基础设施

如果只需要数据库和中间件，后端/前端在本地 IDE 启动：

```bash
# 启动基础设施
docker compose -f docker-compose.yml up -d postgres redis minio etcd milvus

# 本地启动后端
cd backend && pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000

# 本地启动前端
cd frontend && npm install && npm run dev
```

### 数据库迁移

```bash
# 生成迁移脚本（修改模型后）
cd backend && alembic revision --autogenerate -m "描述"

# 执行迁移
make migrate

# 回滚迁移
docker compose exec backend alembic downgrade -1
```

### 代码规范

- Python: `ruff check backend/` / `mypy backend/`
- TypeScript: `cd frontend && npx tsc --noEmit`
- 提交: `{type}({module}): {description}`

---

## 测试

### 运行所有测试

```bash
# 后端测试（425 tests）
make test

# 前端测试（28 tests）
make test-frontend

# 全部测试
make test && make test-frontend
```

### 测试覆盖

| 层级 | 位置 | 文件数 | 测试数 |
|------|------|--------|--------|
| Unit Tests | `backend/tests/unit/` | 17 | ~200 |
| API Tests | `backend/tests/api/` | 8 | ~225 |
| Frontend Tests | `frontend/tests/` | 5 | 28 |
| **Total** | | **30** | **~453** |

### 测试用例结构

```python
class TestLogin:
    """登录 API — 全场景测试"""

    async def test_success(self, async_client):
        """登录成功: code=0, data含access_token/refresh_token, token_type='bearer'"""
        ...
        assert d["code"] == 0
        assert len(d["data"]["access_token"]) > 0
```

---

## 调试

### 查看日志

```bash
# 全部服务日志（实时跟踪）
make dev-logs

# 仅后端日志
docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f backend

# 仅 Celery worker 日志（文档处理）
docker compose logs -f celery-worker

# 最近 100 行
docker compose logs --tail=100 backend
```

### 进入容器调试

```bash
# 进入后端容器
docker compose exec backend bash

# 进入数据库
docker compose exec postgres psql -U knowbase

# 进入 Redis
docker compose exec redis redis-cli
```

### Python 远程调试（debugpy）

```bash
# debugpy 端口已暴露在 :5678
# VSCode launch.json 配置:
{
  "name": "Python: Remote Attach",
  "type": "python",
  "request": "attach",
  "connect": { "host": "localhost", "port": 5678 },
  "pathMappings": [{ "localRoot": "${workspaceFolder}/backend", "remoteRoot": "/app" }]
}
```

### 数据库调试

```bash
# 连接 PostgreSQL
docker compose exec postgres psql -U knowbase

# 常用查询
SELECT count(*) FROM users;
SELECT count(*) FROM documents WHERE status='failed';
SELECT id, username, role FROM users;
```

### API 调试

```bash
# Swagger UI（交互式调试）
open http://localhost:8000/docs

# 健康检查
make health

# 测试某个具体的 API
TOKEN=$(curl -s -X POST http://localhost/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin"}' | python -c "import sys,json; print(json.load(sys.stdin)['data']['access_token'])")

curl http://localhost/api/v1/dashboard/overview \
  -H "Authorization: Bearer $TOKEN"
```

### 前端调试

```bash
# Vite dev server 自带 HMR（热模块替换）
# 修改代码 → 浏览器自动刷新

# React DevTools: 安装浏览器扩展
# Network 面板: 查看 API 请求/响应
# Redux DevTools (Zustand): 查看 store 状态
```

---

## 运维操作

### 健康检查

```bash
# 基础存活检查（进程在不在）
make health

# 完整就绪检查（所有依赖是否可用）
curl http://localhost:8000/api/v1/health/readiness | python -m json.tool

# 监控指标（需要管理员 Token）
curl http://localhost:8000/api/v1/health/metrics \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool
```

### 数据备份

```bash
# 备份全部数据（PostgreSQL + Redis + MinIO + Milvus）
make backup

# 仅备份数据库
docker compose exec postgres pg_dump -U knowbase knowbase > backup.sql

# 仅备份文件
cp -r data/minio /backup/minio-$(date +%Y%m%d)
```

### 容器管理

```bash
# 查看服务状态
docker compose ps

# 重启单个服务
docker compose restart backend

# 扩展 Celery worker（处理大量文档）
docker compose up -d --scale celery-worker=3

# 停止并清理
make clean
```

### 常用 Makefile 命令速查

| 命令 | 说明 |
|------|------|
| `make dev` | 启动开发环境 |
| `make dev-down` | 停止开发环境 |
| `make dev-logs` | 查看开发环境日志 |
| `make dev-restart` | 重启 backend + celery |
| `make test` | 运行后端测试 |
| `make test-frontend` | 运行前端测试 |
| `make prod` | 启动生产环境 |
| `make migrate` | 运行数据库迁移 |
| `make health` | 检查健康状态 |
| `make backup` | 备份数据 |
| `make clean` | 清理所有容器和数据 |
| `make help` | 显示帮助信息 |

---

## API 文档

启动后端后访问：

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### 接口总览（8 个模块，50+ 端点）

| 模块 | Prefix | 主要端点 |
|------|--------|---------|
| 认证 | `/auth` | login / refresh / logout / me |
| 用户管理 | `/users` | CRUD + 密码重置 (admin) |
| 模型管理 | `/models` | CRUD + 连通性测试 + 默认/统计 (admin) |
| 知识库管理 | `/knowledge-bases` | CRUD + 权限授予/撤销 + selectable (admin) |
| 文档处理 | `/documents` | 上传/列表/删除/重新处理/回收站 (admin) |
| 对话 | `/conversations` | CRUD + SSE流式消息 + 反馈 (all) |
| 管理看板 | `/dashboard` | 概览/趋势/分布/质量/高频词/模型使用 (admin) |
| 审计日志 | `/audits` | 列表+筛选+导出 (admin) |
| 健康检查 | `/health` | Liveness / Readiness / Metrics / Alerts |
| 用户组 | `/groups` | CRUD + 成员管理 (admin) |

---

## 项目结构

```
KnowBase/
├── README.md                  # 本文件
├── Makefile                   # 一键操作入口
├── docker-compose.yml         # 基础 Docker 编排
├── docker-compose.dev.yml     # 开发环境覆盖
├── .env / .env.example        # 环境变量
│
├── backend/                   # Python FastAPI 后端
│   ├── app/
│   │   ├── api/v1/            # API 路由（10个模块）
│   │   ├── models/            # SQLAlchemy ORM 模型（12张表）
│   │   ├── schemas/           # Pydantic 校验
│   │   ├── services/          # 业务逻辑层
│   │   ├── connectors/        # 外部连接适配器
│   │   ├── tasks/             # Celery 异步任务
│   │   ├── middleware/        # 中间件（Auth/CORS/RateLimit/Audit）
│   │   └── utils/             # 工具函数
│   ├── tests/                 # 425 个测试
│   │   ├── unit/              # 单元测试（17 files）
│   │   └── api/               # API 测试（8 files）
│   └── alembic/               # 数据库迁移
│
├── frontend/                  # React TypeScript 前端
│   ├── src/
│   │   ├── pages/             # 页面组件（auth/chat/admin）
│   │   ├── components/        # 公共组件
│   │   ├── stores/            # Zustand 状态管理
│   │   └── api/               # API client 封装
│   └── tests/                 # 28 个测试（5 files）
│
├── docker/                    # Docker 配置
│   ├── backend/Dockerfile
│   ├── nginx/nginx.dev.conf + nginx.prod.conf
│   └── celery/Dockerfile
│
├── docs/                      # 设计文档
│   ├── architecture.md        # 架构设计文档
│   ├── development-plan.md    # 开发计划
│   ├── deployment.md          # 部署文档
│   └── development.md         # 开发指南
│
├── scripts/                   # 运维脚本
│   ├── run_tests.sh           # 一键测试
│   ├── backup.sh              # 数据备份
│   └── migrate.sh             # 数据迁移
│
└── data/                      # 运行数据（挂载卷）
    ├── postgres/               # 数据库文件
    ├── minio/                  # 对象存储
    ├── redis/                  # Redis 持久化
    ├── milvus/                 # 向量数据
    ├── models/                 # 本地模型（BGE-M3等）
    └── logs/                   # 应用日志
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| **后端框架** | Python 3.11 / FastAPI / Celery |
| **前端框架** | React 18 / TypeScript / Ant Design 5 / Zustand / Vite |
| **数据库** | PostgreSQL 15 + SQLAlchemy + Alembic |
| **向量库** | Milvus 2.4（文本向量 + 图片向量） |
| **缓存** | Redis 7 |
| **存储** | MinIO (S3 兼容) |
| **RAG** | LlamaIndex / BGE-M3 / BGE-Reranker / jieba |
| **认证** | JWT (Access + Refresh Token) + bcrypt |
| **测试** | Pytest + Vitest + React Testing Library |
| **部署** | Docker Compose + Nginx |
