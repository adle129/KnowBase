# 企业知识库问答系统 — 架构设计文档

---

## 1. 项目目录结构

```
KnowBase/
├── README.md
├── .env                          # ✅ Git — 基础模板，所有变量默认值
├── .env.dev                      # ✅ Git — 开发环境覆盖
├── .env.example                  # ✅ Git — 无密钥参考模板
├── .env.staging                  # ❌ Git — 预发布环境（gitignore）
├── .env.prod                     # ❌ Git — 生产环境（gitignore）
├── .gitignore
├── docker-compose.yml            # 基础编排（所有环境公共服务定义）
├── docker-compose.dev.yml        # 开发环境覆盖
├── docker-compose.prod.yml       # 生产环境覆盖
├── Makefile                      # 常用命令快捷方式
│
├── docker/
│   ├── backend/
│   │   ├── Dockerfile            # 多阶段构建（dev/prod 共用）
│   │   └── entrypoint.sh         # 启动脚本（迁移 + 模型下载）
│   ├── nginx/
│   │   ├── nginx.dev.conf        # 开发环境 Nginx 配置
│   │   └── nginx.prod.conf       # 生产环境 Nginx 配置
│   └── celery/
│       └── Dockerfile            # 复用 backend 镜像，不同 CMD
│
├── backend/
│   ├── pyproject.toml            # Python 项目配置 & 依赖
│   ├── alembic.ini               # 数据库迁移配置
│   ├── alembic/
│   │   └── versions/             # 迁移脚本
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               # FastAPI 应用入口
│   │   ├── config.py             # 配置类（读取 .env）
│   │   ├── dependencies.py       # 依赖注入
│   │   ├── exceptions.py         # 全局异常定义
│   │   ├── middleware/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py           # JWT 认证中间件
│   │   │   ├── audit.py          # 审计日志中间件
│   │   │   ├── cors.py           # CORS 配置
│   │   │   ├── rate_limit.py     # 速率限制
│   │   │   └── metrics.py        # 请求统计中间件
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py           # v1 路由聚合
│   │   │   │   ├── auth.py             # 认证接口
│   │   │   │   ├── users.py            # 用户管理
│   │   │   │   ├── knowledge_bases.py  # 知识库管理
│   │   │   │   ├── documents.py        # 文档管理
│   │   │   │   ├── conversations.py    # 对话接口
│   │   │   │   ├── messages.py         # 消息接口
│   │   │   │   ├── models.py           # 模型管理
│   │   │   │   ├── groups.py           # 用户组管理
│   │   │   │   ├── dashboard.py        # 数据概览
│   │   │   │   ├── audits.py           # 审计日志
│   │   │   │   └── health.py           # 健康检查
│   │   │   └── deps.py                 # API 层依赖
│   │   ├── models/                # SQLAlchemy 数据模型
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── user.py
│   │   │   ├── knowledge_base.py
│   │   │   ├── document.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   ├── model_config.py
│   │   │   ├── user_group.py
│   │   │   ├── audit_log.py
│   │   │   ├── capacity_alert.py
│   │   │   └── recycle_bin.py
│   │   ├── schemas/               # Pydantic 请求/响应 Schema
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── user.py
│   │   │   ├── knowledge_base.py
│   │   │   ├── document.py
│   │   │   ├── conversation.py
│   │   │   ├── message.py
│   │   │   ├── model_config.py
│   │   │   ├── group.py
│   │   │   ├── dashboard.py
│   │   │   ├── health.py
│   │   │   └── common.py          # 通用 Schema（分页、响应包装）
│   │   ├── services/              # 业务逻辑层
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py
│   │   │   ├── user_service.py
│   │   │   ├── knowledge_base_service.py
│   │   │   ├── document_service.py
│   │   │   ├── conversation_service.py
│   │   │   ├── rag_service.py      # RAG 核心逻辑
│   │   │   ├── retrieval_service.py # 检索（混合检索 + RRF + Reranker）
│   │   │   ├── chunking_service.py  # 分块策略（含语言感知）
│   │   │   ├── embedding_service.py # 向量化
│   │   │   ├── model_service.py     # 模型管理 & 健康检查
│   │   │   ├── health_service.py    # 健康检查 & 容量监控 & 告警
│   │   │   ├── file_service.py      # 文件处理 & MinIO
│   │   │   ├── ocr_service.py       # OCR 识别
│   │   │   ├── language_service.py  # 语言检测 & 分词
│   │   │   ├── audit_service.py
│   │   │   └── dashboard_service.py
│   │   ├── tasks/                 # Celery 异步任务
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py      # Celery 实例 & 配置
│   │   │   ├── document_tasks.py  # 文档处理任务
│   │   │   ├── health_check_tasks.py # 模型健康检查定时任务
│   │   │   └── metrics_collector.py  # 容量指标采集定时任务
│   │   ├── connectors/            # 外部连接适配器
│   │   │   ├── __init__.py
│   │   │   ├── llm_adapter.py     # 统一 LLM 调用接口
│   │   │   ├── embedding_adapter.py
│   │   │   ├── reranker_adapter.py
│   │   │   ├── vector_store.py    # Milvus / Qdrant 统一操作
│   │   │   └── storage.py         # MinIO 操作封装
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── crypto.py          # API Key 加密解密
│   │       ├── file_parser.py     # 文件格式解析器
│   │       ├── text_splitter.py   # 文本分块工具（语言感知）
│   │       └── logging.py         # 结构化日志配置
│   └── tests/
│       ├── conftest.py            # Pytest fixtures & 配置
│       ├── unit/
│       │   ├── test_chunking.py
│       │   ├── test_language.py
│       │   ├── test_retrieval.py
│       │   ├── test_crypto.py
│       │   ├── test_file_parser.py
│       │   └── ...
│       ├── api/
│       │   ├── test_auth.py
│       │   ├── test_users.py
│       │   ├── test_knowledge_bases.py
│       │   ├── test_documents.py
│       │   ├── test_conversations.py
│       │   └── ...
│       └── integration/
│           ├── test_document_flow.py   # 上传 → 处理 → 检索 全流程
│           ├── test_qa_flow.py         # 对话问答全流程
│           └── test_permission_flow.py # 权限变更全流程
│
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── .env.development
│   ├── .env.production
│   ├── public/
│   ├── src/
│   │   ├── main.tsx                  # 入口
│   │   ├── App.tsx                   # 路由配置
│   │   ├── api/                      # API 请求封装层
│   │   │   ├── client.ts             # Axios 实例（拦截器、Token 刷新）
│   │   │   ├── auth.ts
│   │   │   ├── users.ts
│   │   │   ├── knowledgeBases.ts
│   │   │   ├── documents.ts
│   │   │   ├── conversations.ts
│   │   │   ├── models.ts
│   │   │   ├── dashboard.ts
│   │   │   └── groups.ts
│   │   ├── hooks/                    # 自定义 Hooks
│   │   ├── components/               # 公共组件
│   │   │   ├── layout/
│   │   │   ├── common/
│   │   │   └── chat/
│   │   │       ├── ChatWindow.tsx
│   │   │       ├── MessageBubble.tsx
│   │   │       ├── SourcePanel.tsx
│   │   │       └── ModelSelector.tsx
│   │   ├── pages/                    # 页面组件
│   │   │   ├── admin/
│   │   │   │   ├── Dashboard.tsx
│   │   │   │   ├── UserManagement.tsx
│   │   │   │   ├── KnowledgeBaseManagement.tsx
│   │   │   │   ├── DocumentManagement.tsx
│   │   │   │   ├── ModelManagement.tsx
│   │   │   │   └── AuditLogs.tsx
│   │   │   └── chat/
│   │   │       ├── ChatPage.tsx       # 三栏布局主对话页
│   │   │       └── HistoryPanel.tsx
│   │   ├── stores/                   # 状态管理（Zustand）
│   │   │   ├── authStore.ts
│   │   │   ├── chatStore.ts
│   │   │   └── appStore.ts
│   │   ├── types/                    # TypeScript 类型定义
│   │   ├── utils/
│   │   └── styles/
│   └── tests/
│       ├── unit/
│       └── integration/
│
├── scripts/
│   ├── run_tests.sh                  # 一键运行所有测试
│   ├── backup.sh                     # 数据备份脚本
│   ├── migrate.sh                    # 数据迁移脚本
│   ├── rollback.sh                   # 快速回滚脚本
│   ├── deploy-check.sh               # 部署前检查清单
│   ├── seed_data.py                  # 初始化种子数据
│   └── download_models.py            # 首次启动下载 BGE-M3 等本地模型
│
├── .github/
│   └── workflows/
│       ├── pr.yml                    # PR 流水线
│       ├── staging.yml               # Staging 集成 + 部署流水线
│       └── release.yml               # 生产发布流水线
│
├── data/                             # 数据盘挂载点
│   ├── postgres/                     # PostgreSQL 数据
│   ├── minio/                        # MinIO 文件存储
│   ├── redis/                        # Redis 持久化
│   ├── milvus/                       # Milvus 向量数据
│   └── logs/                         # 应用日志
│
└── docs/
    ├── architecture.md               # 架构设计文档
    ├── development-plan.md           # 模块开发顺序与任务列表
    ├── api/                          # API 文档（自动生成补充）
    ├── deployment.md                 # 部署文档
    └── development.md                # 开发指南
```

---

## 2. 技术栈选型及理由

| 层次 | 技术 | 理由 |
|------|------|------|
| **后端框架** | Python 3.11+ / FastAPI | 需求指定；异步原生支持 SSE 流式输出；自动 OpenAPI 文档生成；Pydantic 类型校验 |
| **前端框架** | React 18 + TypeScript | 生态最成熟、社区最大；流式 SSE 消费方案丰富（EventSource / fetch stream）；状态管理用 Zustand（轻量，TS 友好） |
| **UI 组件库** | Ant Design 5 | 企业级后台管理组件最全面；中文支持好；Table/Form/Upload 开箱即用 |
| **关系数据库** | PostgreSQL 15 | 需求指定；支持 JSONB 存储灵活配置；`zhparser` 扩展可辅助中文全文搜索 |
| **文本向量库** | Milvus 2.4 | 需求候选之一；支持混合检索（向量+标量过滤）、多 Collection、内置 jieba 分词器用于中文 BM25、与 LlamaIndex 深度集成 |
| **图片向量库** | 同上 Milvus（独立 Collection） | 文本和图片分别存储在不同 Collection 中，不需要额外实例 |
| **缓存 / 消息队列** | Redis 7 | 需求指定；会话管理 + 检索结果缓存 + Celery Broker |
| **文件存储** | MinIO | 需求指定；S3 兼容 API，支持本地部署，备份迁移简单 |
| **RAG 框架** | LlamaIndex | 检索管道更清晰；内置混合检索 + RRF + ReRanker 后处理模块；支持多种 Embedding 和 LLM 的 Adapter 模式；文档解析器更丰富 |
| **异步任务** | Celery (Redis broker) | 生态成熟；异步文档处理 + 定时健康检查 |
| **Embedding（本地）** | BGE-M3 | 多语言语义空间统一，中英文向量质量均属一流，1024 维 |
| **Reranker（本地）** | BGE-Reranker-v2-m3 | 原生支持中英文交叉编码，重排序效果一致 |
| **OCR** | PaddleOCR | 百度出品，中英文识别准确率高，支持中英混排 |
| **文档解析** | PyMuPDF(PDF) / python-docx / openpyxl / python-pptx | 各格式专业解析库，输出 Unicode 文本不区分语言 |
| **中文分词** | jieba | 中文分词 + 关键词提取；BM25 索引和检索时使用 |
| **英文 NLP** | spaCy (en_core_web_sm) | 句子分割、词干提取、stopwords 过滤 |
| **语言检测** | fasttext-langdetect | 文档上传时自动检测语言，查询时检测用户输入语言 |
| **认证** | python-jose (JWT) + bcrypt | JWT + Refresh Token 双 Token 机制 |
| **数据库迁移** | Alembic | SQLAlchemy 官方迁移工具 |
| **测试** | Pytest + pytest-asyncio + Playwright (前端 E2E) | Python 测试标准；Playwright 覆盖前端关键流程 |
| **日志** | structlog | 结构化 JSON 日志输出 |
| **反向代理** | Nginx | 前端静态资源 + API 反向代理 + SSE 长连接支持 |

---

## 3. 数据库表结构设计（PostgreSQL）

### 3.1 用户与权限

```sql
-- 用户表
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(64) NOT NULL UNIQUE,
    password_hash   VARCHAR(256) NOT NULL,
    email           VARCHAR(128),
    display_name    VARCHAR(128),
    role            VARCHAR(16) NOT NULL DEFAULT 'user',  -- super_admin | kb_admin | user
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 用户组
CREATE TABLE user_groups (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(128) NOT NULL UNIQUE,
    description     TEXT,
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 用户-组关联
CREATE TABLE user_group_members (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    group_id        UUID NOT NULL REFERENCES user_groups(id) ON DELETE CASCADE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, group_id)
);
```

### 3.2 知识库与权限

```sql
-- 知识库
CREATE TABLE knowledge_bases (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(256) NOT NULL,
    description     TEXT,
    visibility      VARCHAR(16) NOT NULL DEFAULT 'private',  -- public | private
    chunk_config    JSONB DEFAULT '{}',   -- 知识库级分块配置覆盖（含语言相关参数）
    storage_limit_mb BIGINT DEFAULT 10240, -- 默认10GB
    doc_count       INT DEFAULT 0,
    total_size_bytes BIGINT DEFAULT 0,
    created_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 知识库权限（查询权限）
CREATE TABLE kb_query_permissions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kb_id           UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    target_type     VARCHAR(16) NOT NULL, -- user | group
    target_id       UUID NOT NULL,         -- user_id 或 group_id
    granted_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kb_id, target_type, target_id)
);

-- 知识库管理权限
CREATE TABLE kb_manage_permissions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kb_id           UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    target_type     VARCHAR(16) NOT NULL, -- user | group
    target_id       UUID NOT NULL,
    granted_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kb_id, target_type, target_id)
);
```

### 3.3 文档

```sql
-- 文档表
CREATE TABLE documents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kb_id           UUID NOT NULL REFERENCES knowledge_bases(id) ON DELETE CASCADE,
    filename        VARCHAR(512) NOT NULL,
    file_type       VARCHAR(16) NOT NULL,  -- pdf | docx | xlsx | pptx | txt | png | jpg
    file_size_bytes BIGINT NOT NULL,
    file_hash       VARCHAR(64),           -- SHA-256 去重/覆盖判断
    language        VARCHAR(8),            -- 检测到的文档语言：zh | en | mixed （见第8章多语言支持）
    chunk_count     INT DEFAULT 0,
    storage_path    VARCHAR(1024) NOT NULL, -- MinIO object key
    status          VARCHAR(16) NOT NULL DEFAULT 'pending',  -- pending|processing|ready|failed
    fail_reason     TEXT,
    retry_count     INT DEFAULT 0,
    processed_at    TIMESTAMPTZ,
    uploaded_by     UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ              -- 软删除标记
);

-- 文档分块记录（关联向量ID）
CREATE TABLE document_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index     INT NOT NULL,
    chunk_text      TEXT NOT NULL,
    vector_id       VARCHAR(256),            -- Milvus 中对应向量ID
    char_count      INT,
    language        VARCHAR(8),              -- 该分块的语言
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 回收站
CREATE TABLE recycle_bin (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL,
    kb_id           UUID NOT NULL,
    filename        VARCHAR(512),
    file_size_bytes BIGINT,
    deleted_by      UUID REFERENCES users(id),
    deleted_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at      TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '30 days')
);
```

### 3.4 对话

```sql
-- 对话表
CREATE TABLE conversations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(512) DEFAULT '新对话',
    model_id        UUID REFERENCES model_configs(id),
    kb_ids          UUID[] DEFAULT '{}',     -- 关联的知识库ID数组
    message_count   INT DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 消息表
CREATE TABLE messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            VARCHAR(16) NOT NULL,    -- user | assistant | system
    content         TEXT NOT NULL,
    sources         JSONB DEFAULT '[]',      -- 引用来源 [{doc_name, kb_name, chunk_text, score, doc_id}]
    model_id        UUID REFERENCES model_configs(id),
    token_count     INT,
    feedback        VARCHAR(16),             -- like | dislike | null
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### 3.5 模型配置

```sql
-- 模型配置表
CREATE TABLE model_configs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(128) NOT NULL,
    category        VARCHAR(16) NOT NULL,    -- llm | embedding | reranker | multimodal
    provider        VARCHAR(32) NOT NULL,    -- openai | ollama | vllm | local
    api_base_url    VARCHAR(512),
    api_key_enc     TEXT,                    -- 加密存储的API Key
    model_name      VARCHAR(256) NOT NULL,   -- 实际模型名 (gpt-4, bge-m3, etc.)
    supported_langs VARCHAR(32) DEFAULT 'zh,en',  -- 支持的语言，逗号分隔
    is_default      BOOLEAN DEFAULT FALSE,
    is_enabled      BOOLEAN DEFAULT TRUE,
    config          JSONB DEFAULT '{}',      -- 额外参数 (temperature, max_tokens等)
    health_status   VARCHAR(16) DEFAULT 'unknown', -- healthy|unhealthy|unknown
    health_fail_count INT DEFAULT 0,
    last_health_check TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 模型使用统计表
CREATE TABLE model_usage_stats (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id        UUID NOT NULL REFERENCES model_configs(id) ON DELETE CASCADE,
    date            DATE NOT NULL,
    call_count      INT DEFAULT 0,
    total_tokens    BIGINT DEFAULT 0,
    avg_response_ms FLOAT DEFAULT 0,
    error_count     INT DEFAULT 0,
    UNIQUE (model_id, date)
);
```

### 3.6 审计日志

```sql
CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    action          VARCHAR(64) NOT NULL,    -- kb_create|kb_delete|doc_upload|permission_grant|user_create|...
    operator_id     UUID REFERENCES users(id),
    operator_ip     INET,
    target_type     VARCHAR(32),             -- kb|document|user|group|permission
    target_id       UUID,
    detail          JSONB DEFAULT '{}',      -- 变更详情
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 索引
CREATE INDEX idx_audit_operator ON audit_logs(operator_id);
CREATE INDEX idx_audit_created_at ON audit_logs(created_at);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_documents_kb_id ON documents(kb_id);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_messages_conv_id ON messages(conversation_id);
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
```

---

## 4. 向量库 Collection 设计（Milvus）

### 4.1 文本向量 Collection — `text_chunks`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | VARCHAR (PK) | 与 `document_chunks.vector_id` 对应 |
| `chunk_text` | VARCHAR (max 65535) | 原始分块文本 |
| `embedding` | FLOAT_VECTOR (1024) | BGE-M3 向量（1024维） |
| `kb_id` | VARCHAR | 知识库 ID（标量过滤） |
| `doc_id` | VARCHAR | 文档 ID |
| `chunk_index` | INT64 | 分块序号 |
| `language` | VARCHAR | 分块语言（zh/en/mixed），用于检索时语言过滤 |
| `file_type` | VARCHAR | 源文件类型 |
| `char_count` | INT64 | 字符数 |
| `created_at` | INT64 | Unix 时间戳 |

**索引**：HNSW on `embedding`（M=16, efConstruction=200）；标量索引 on `kb_id`, `doc_id`, `language`

**Partition Key**：`kb_id`（加速知识库级过滤检索）

**中文 BM25 配置**：Milvus 2.4 内置 jieba analyzer，建 Collection 时指定：
```json
{
  "analyzer": "jieba",
  "enable_match": true
}
```
在 `chunk_text` 字段上启用全文索引。

### 4.2 图片向量 Collection — `image_chunks`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | VARCHAR (PK) | 与 document_chunks.vector_id 对应 |
| `image_caption` | VARCHAR | 图片描述/OCR文本（用于 BM25 检索） |
| `embedding` | FLOAT_VECTOR (1024) | 图片 Embedding |
| `kb_id` | VARCHAR | 知识库 ID |
| `doc_id` | VARCHAR | 文档 ID |
| `chunk_index` | INT64 | 分块序号 |
| `language` | VARCHAR | OCR 文本语言 |
| `storage_path` | VARCHAR | MinIO 中图片路径 |
| `created_at` | INT64 | Unix 时间戳 |

**索引**：HNSW on `embedding`；标量索引 + jieba 全文索引 on `image_caption`

**Partition Key**：`kb_id`

---

## 5. 核心模块划分与依赖关系

### 5.1 分层架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                           API Layer (FastAPI)                        │
│  auth | users | kb | documents | conversations | models | dashboard  │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ (依赖)
┌───────────────────────────▼─────────────────────────────────────────┐
│                        Service Layer                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │
│  │  auth_service │  │  user_service│  │  rag_service (核心编排)  │  │
│  │  (JWT+密码)   │  │  (CRUD+权限) │  │  ┌──────────────────┐   │  │
│  └──────────────┘  └──────────────┘  │  │ retrieval_service│   │  │
│                                       │  │ (混合检索+RRF+   │   │  │
│  ┌──────────────┐  ┌──────────────┐  │  │  Reranker)       │   │  │
│  │ kb_service   │  │ doc_service  │  │  └──────────────────┘   │  │
│  │ (知识库CRUD) │  │ (文档生命周期)│  │  ┌──────────────────┐   │  │
│  └──────────────┘  └──────────────┘  │  │ embedding_service│   │  │
│                                       │  └──────────────────┘   │  │
│  ┌──────────────┐  ┌──────────────┐  │  ┌──────────────────┐   │  │
│  │ model_service│  │audit_service │  │  │ chunking_service │   │  │
│  │ (模型管理+   │  │ (审计日志)   │  │  │ (语言感知分块)   │   │  │
│  │  健康检查)   │  └──────────────┘  │  └──────────────────┘   │  │
│  └──────────────┘                    │  ┌──────────────────┐   │  │
│  ┌──────────────┐  ┌──────────────┐  │  │ language_service │   │  │
│  │ conv_service │  │ file_service │  │  │ (检测+分词)      │   │  │
│  │ (对话管理)   │  │ (文件解析+   │  │  └──────────────────┘   │  │
│  └──────────────┘  │  MinIO操作)  │  └──────────────────────────┘  │
│                    └──────────────┘                                │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ (依赖)
┌───────────────────────────▼─────────────────────────────────────────┐
│                       Connector Layer                                │
│  llm_adapter | embedding_adapter | reranker_adapter | vector_store   │
│  (统一接口，屏蔽不同 Provider 差异)           | storage (MinIO)      │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                       Task Layer (Celery)                            │
│  document_tasks (异步文档处理链)  |  health_check_tasks (定时检查)    │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.2 关键调用链

```
api/v1/conversations/{id}/messages (POST, SSE)
  → services/rag_service              # RAG 核心编排
      → services/language_service      # 检测 query 语言
      → services/retrieval_service     # 混合检索
          → connectors/embedding_adapter  # query 向量化
          → connectors/vector_store       # Milvus 向量检索 + BM25 检索
          → RRF 融合 + 结果去重
      → connectors/reranker_adapter    # 可选重排序
      → services/conversation_service  # 构建上下文 messages
      → connectors/llm_adapter         # 流式调用 LLM
      → services/audit_service         # 审计记录

api/v1/knowledge-bases/{kb_id}/documents/upload (POST)
  → services/document_service
      → services/language_service      # 检测文档语言
      → services/file_service          # 解析文件（根据格式和语言选择解析器）
      → services/ocr_service           # 如果需要 OCR
      → services/chunking_service      # 语言感知分块
      → services/embedding_service     # 批量向量化
      → connectors/vector_store        # 批量写入向量 + BM25 索引
  → tasks/document_tasks              # 以上在 Celery 异步执行
```

### 5.3 模块依赖图

```
┌─────────────────────────────────────────────────────────────┐
│                        API 层                                │
│  auth.py  users.py  kb.py  documents.py  conversations.py   │
│  models.py  groups.py  dashboard.py  audits.py  health.py   │
└──────────┬──────────┬──────────┬──────────┬────────────────┘
           │          │          │          │
    ┌──────▼──┐ ┌─────▼───┐ ┌───▼────┐ ┌───▼──────────┐
    │  Auth   │ │  User   │ │  Doc   │ │  RAG         │
    │ Service │ │ Service │ │ Service│ │  Service     │
    └────┬────┘ └────┬────┘ └───┬────┘ └──┬────┬──────┘
         │          │         │         │    │
         │    ┌─────▼────┐    │    ┌────▼──┐ │
         │    │  Group   │    │    │Lang   │ │
         │    │  Service │    │    │Service│ │
         │    └──────────┘    │    └───┬───┘ │
         │                    │        │     │
    ┌────▼────────────────────▼────────▼─────▼──┐
    │              Connector 层                  │
    │  llm_adapter  embedding_adapter            │
    │  reranker_adapter  vector_store  storage   │
    └───────────────────────────────────────────┘
```

---

## 6. API 接口设计规范

### 6.1 通用规范

- **Base URL**：`/api/v1/`
- **请求格式**：JSON (`Content-Type: application/json`)
- **文件上传**：`multipart/form-data`
- **流式输出**：SSE (`text/event-stream`)
- **认证方式**：`Authorization: Bearer <access_token>`
- **响应格式**：

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "request_id": "uuid"
}
```

- **分页格式**：

```json
{
  "items": [...],
  "total": 150,
  "page": 1,
  "page_size": 20,
  "pages": 8
}
```

### 6.2 接口清单

```
认证 (Auth)
  POST   /api/v1/auth/login                 # 登录，返回 access + refresh token
  POST   /api/v1/auth/refresh               # 刷新 access token
  POST   /api/v1/auth/logout                # 登出，失效 refresh token
  GET    /api/v1/auth/me                     # 获取当前用户信息

用户管理 (Admin)
  GET    /api/v1/users                       # 用户列表（分页+搜索）
  POST   /api/v1/users                       # 创建用户
  GET    /api/v1/users/{id}                  # 用户详情
  PUT    /api/v1/users/{id}                  # 更新用户
  DELETE /api/v1/users/{id}                  # 删除用户
  PUT    /api/v1/users/{id}/password         # 重置密码

用户组 (Admin)
  GET    /api/v1/groups                      # 用户组列表
  POST   /api/v1/groups                      # 创建用户组
  PUT    /api/v1/groups/{id}                 # 更新用户组
  DELETE /api/v1/groups/{id}                 # 删除用户组
  POST   /api/v1/groups/{id}/members         # 添加成员
  DELETE /api/v1/groups/{id}/members/{uid}   # 移除成员

知识库 (Admin + KB Admin)
  GET    /api/v1/knowledge-bases             # 知识库列表
  POST   /api/v1/knowledge-bases             # 创建知识库
  GET    /api/v1/knowledge-bases/{id}        # 知识库详情
  PUT    /api/v1/knowledge-bases/{id}        # 更新知识库
  DELETE /api/v1/knowledge-bases/{id}        # 删除知识库
  GET    /api/v1/knowledge-bases/{id}/permissions  # 查看权限
  POST   /api/v1/knowledge-bases/{id}/permissions  # 授予权限
  DELETE /api/v1/knowledge-bases/{id}/permissions/{perm_id}  # 撤销权限

文档 (Admin + KB Admin)
  GET    /api/v1/knowledge-bases/{kb_id}/documents        # 文档列表
  POST   /api/v1/knowledge-bases/{kb_id}/documents/upload # 上传文档
  GET    /api/v1/documents/{id}                           # 文档详情
  DELETE /api/v1/documents/{id}                           # 删除文档（进回收站）
  POST   /api/v1/documents/{id}/reprocess                # 重新处理
  GET    /api/v1/documents/{id}/download                  # 下载原文
  GET    /api/v1/recycle-bin                              # 回收站列表
  POST   /api/v1/recycle-bin/{id}/restore                 # 恢复
  DELETE /api/v1/recycle-bin/{id}                         # 永久删除

模型管理 (Admin)
  GET    /api/v1/models                       # 模型列表（按类别筛选）
  POST   /api/v1/models                       # 添加模型
  GET    /api/v1/models/{id}                  # 模型详情
  PUT    /api/v1/models/{id}                  # 更新模型配置
  DELETE /api/v1/models/{id}                  # 删除模型
  POST   /api/v1/models/{id}/test-connection  # 连通性测试
  POST   /api/v1/models/{id}/set-default      # 设为默认
  GET    /api/v1/models/{id}/stats            # 使用统计

对话 (All Users)
  GET    /api/v1/conversations                # 历史对话列表（分页+搜索）
  POST   /api/v1/conversations                # 新建对话
  GET    /api/v1/conversations/{id}           # 对话详情（含消息列表）
  PUT    /api/v1/conversations/{id}           # 更新（重命名等）
  DELETE /api/v1/conversations/{id}           # 删除对话
  POST   /api/v1/conversations/{id}/messages  # 发送消息（SSE流式响应）
  POST   /api/v1/conversations/{id}/messages/{msg_id}/feedback  # 点赞/踩
  GET    /api/v1/conversations/{id}/export    # 导出对话 (md/pdf)

管理看板 (Admin)
  GET    /api/v1/dashboard/overview           # 数据概览
  GET    /api/v1/dashboard/qa-trends          # 近7天提问趋势
  GET    /api/v1/dashboard/kb-distribution    # 知识库文档占比
  GET    /api/v1/dashboard/qa-quality         # 问答质量报告
  GET    /api/v1/dashboard/hot-questions      # 高频提问词云
  GET    /api/v1/dashboard/model-usage        # 模型使用汇总

审计日志 (Admin)
  GET    /api/v1/audits                       # 审计日志列表（分页+筛选）
  GET    /api/v1/audits/export                # 导出审计日志

健康检查 (Public / Admin)
  GET    /api/v1/health                       # 基础存活检查 (Liveness)
  GET    /api/v1/health/readiness             # 就绪检查（DB、Redis、Milvus、MinIO、Celery、Disk）
  GET    /api/v1/health/metrics               # 容量监控指标（需认证）
  GET    /api/v1/health/alerts                # 告警列表（Admin，分页+筛选）
  POST   /api/v1/health/alerts/{id}/acknowledge  # 确认告警（Admin）
```

### 6.3 SSE 流式消息协议

```
event: token
data: {"content": "这是", "delta": "这是"}

event: token
data: {"content": "答案", "delta": "答案"}

event: sources
data: {"sources": [{"doc_name": "xxx.pdf", "kb_name": "技术文档", "chunk_text": "...", "score": 0.92}]}

event: done
data: {"message_id": "uuid", "total_tokens": 1500}

event: error
data: {"code": 5001, "message": "模型调用超时"}
```

---

## 7. Docker Compose 服务拆分

### 7.1 服务列表

| 服务名 | 镜像 | 职责 | 端口 | 数据卷 |
|--------|------|------|------|--------|
| `nginx` | nginx:alpine | 反向代理、静态资源、SSE 长连接 | 80, 443 | `./nginx/nginx.conf` |
| `frontend` | node:20-alpine (dev) / 构建产物挂载 nginx (prod) | React SPA | 3000 (dev) | `./frontend:/app` |
| `backend` | python:3.11-slim | FastAPI 应用 | 8000 | `./backend:/app`, `/data/logs` |
| `celery-worker` | python:3.11-slim | 异步文档处理 | — | 同 backend |
| `celery-beat` | python:3.11-slim | 定时任务调度（模型健康检查等） | — | 同 backend |
| `postgres` | postgres:15-alpine | 关系数据库 | 5432 | `./data/postgres:/var/lib/postgresql/data` |
| `redis` | redis:7-alpine | 缓存 + Celery Broker | 6379 | `./data/redis:/data` |
| `milvus` | milvusdb/milvus:v2.4 | 向量数据库 | 19530, 9091 | `./data/milvus:/var/lib/milvus` |
| `etcd` | quay.io/coreos/etcd:v3.5 | Milvus 元数据存储 | 2379 | `./data/etcd:/etcd-data` |
| `minio` | minio/minio:latest | 对象存储 | 9000, 9001 | `./data/minio:/data` |

### 7.2 服务拓扑图

```
┌────────────────────────────────────────────────────────────┐
│                       Nginx (反向代理)                     │
│                    Port: 80 / 443                          │
└──────────┬──────────┬──────────┬──────────┬───────────────┘
           │          │          │          │
    ┌──────▼──┐ ┌─────▼───┐ ┌───▼────┐ ┌──▼────────┐
    │ Frontend│ │ Backend │ │Celery  │ │Celery Beat │
    │ (React) │ │(FastAPI)│ │Worker  │ │(定时任务)   │
    │  :3000  │ │  :8000  │ │        │ │            │
    └─────────┘ └───┬──┬──┘ └───┬────┘ └─────┬──────┘
                    │  │        │            │
          ┌─────────┘  │        │            │
          │            │        │            │
    ┌─────▼───┐ ┌──────▼──┐ ┌──▼────┐ ┌─────▼──────┐
    │PostgreSQL│ │  Redis  │ │Milvus │ │   MinIO    │
    │  :5432  │ │  :6379  │ │ :19530│ │ :9000/:9001│
    │          │ │         │ │:9091  │ │            │
    └─────────┘ └─────────┘ └───┬───┘ └────────────┘
                                │
                          ┌─────▼───┐
                          │  etcd   │
                          │(Milvus  │
                          │ 依赖)   │
                          └─────────┘
```

### 7.3 关键设计决策

1. **数据持久化在 `./data/`**：所有有状态服务的数据目录挂载在统一的数据盘路径下，方便备份迁移。
2. **开发环境 `docker-compose.dev.yml`**：Backend 和 Frontend 使用 bind mount + hot reload，Postgres/Redis/Milvus/MinIO 保持不变。
3. **Celery Worker 可水平扩展**：`docker-compose --scale celery-worker=3` 应对高并发文档处理。
4. **Nginx 统一入口**：SSL 终结、静态资源缓存、SSE 长连接超时调整（`proxy_read_timeout 600s`）。
5. **Milvus 依赖 etcd**：Milvus 2.x 使用 etcd 存储元数据，需要独立服务。
6. **BGE-M3 模型**：首次启动时通过脚本下载到共享卷，各服务通过挂载访问（避免每个容器都下载一份）。

### 7.4 多环境配置方案

#### 7.4.1 环境分层总览

系统通过 **三段式覆盖机制** 实现多环境管理：

```
┌──────────────────────────────────────────────────────────────┐
│                      .env (基础模板)                          │
│  定义所有变量及默认值，不包含密钥，提交到 Git                   │
│  含占位符: JWT_SECRET_KEY=<generate-random-64-chars>          │
└───────────────────────────┬──────────────────────────────────┘
                            │ 被覆盖
            ┌───────────────┼───────────────┐
            │               │               │
    ┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
    │ .env.dev     │ │ .env.staging│ │ .env.prod   │
    │ DEBUG=true   │ │ DEBUG=false │ │ DEBUG=false  │
    │ 本地密钥     │ │ 预发布密钥   │ │ 生产密钥     │
    │ 弱密码       │ │ 强密码      │ │ 强密码       │
    └──────┬───────┘ └──────┬──────┘ └──────┬──────┘
           │                │               │
           │        不提交 Git            不提交 Git
           │        内部共享              仅运维持有
           │
    提交 Git（开发环境密钥不敏感，
    仅限内网开发使用）
```

**覆盖规则**：`docker-compose.yml` 中 `env_file` 按优先级加载：
1. 先读 `.env`（基础默认值）
2. 再读 `.env.{environment}`（覆盖基础值）
3. Shell 环境变量优先级最高（CI/CD 注入密钥）

#### 7.4.2 文件结构

```
KnowBase/
├── .env                         # ✅ Git — 基础模板，含所有变量和默认值
├── .env.dev                     # ✅ Git — 开发环境，本地密钥（内网安全）
├── .env.staging                 # ❌ Git — 预发布环境（gitignore）
├── .env.prod                    # ❌ Git — 生产环境（gitignore）
├── .env.example                 # ✅ Git — 无密钥模板，新开发者参考
│
├── docker-compose.yml           # 基础编排（所有环境共享的公共定义）
├── docker-compose.dev.yml       # 开发环境覆盖（仅覆盖差异项）
├── docker-compose.prod.yml      # 生产环境覆盖
│
├── docker/
│   ├── backend/
│   │   ├── Dockerfile           # 多阶段构建（dev/prod 共用）
│   │   └── entrypoint.sh        # 启动脚本
│   ├── nginx/
│   │   ├── nginx.dev.conf       # 开发环境 — 代理到 Vite dev server
│   │   └── nginx.prod.conf      # 生产环境 — 直接 serve 静态文件
│   └── celery/
│       └── Dockerfile           # 与 backend 共用镜像，不同 CMD
│
└── Makefile                     # 封装的 docker-compose 命令
```

#### 7.4.3 docker-compose.yml — 公共定义

公共编排文件定义所有服务的基础配置，不包含环境特定内容：

```yaml
# docker-compose.yml
# 所有环境共享的公共定义，不包含 env_file、端口暴露、资源限制等差异项

version: '3.8'

services:
  # ======== 基础设施（所有环境一致）========

  postgres:
    image: postgres:15-alpine
    volumes:
      - ./data/postgres:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-knowbase}"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 10s
    restart: unless-stopped
    networks:
      - knowbase-net

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
    volumes:
      - ./data/redis:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3
    restart: unless-stopped
    networks:
      - knowbase-net

  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    volumes:
      - ./data/minio:/data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 15s
      timeout: 10s
      retries: 3
    restart: unless-stopped
    networks:
      - knowbase-net

  etcd:
    image: quay.io/coreos/etcd:v3.5
    command: etcd -advertise-client-urls=http://127.0.0.1:2379 -listen-client-urls http://0.0.0.0:2379 --data-dir /etcd-data
    volumes:
      - ./data/etcd:/etcd-data
    networks:
      - knowbase-net

  milvus:
    image: milvusdb/milvus:v2.4
    command: ["milvus", "run", "standalone"]
    volumes:
      - ./data/milvus:/var/lib/milvus
    depends_on:
      etcd:
        condition: service_started
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9091/healthz"]
      interval: 15s
      timeout: 10s
      retries: 3
      start_period: 30s
    restart: unless-stopped
    networks:
      - knowbase-net

  # ======== 应用服务（镜像统一，环境覆盖差异）========

  backend: &backend-base
    build:
      context: .
      dockerfile: docker/backend/Dockerfile
      args:
        ENV: ${ENVIRONMENT:-dev}
    volumes:
      - ./data/logs:/data/logs
      - ./data/models:/data/models    # BGE-M3 等本地模型共享卷
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      milvus:
        condition: service_healthy
      minio:
        condition: service_healthy
    restart: unless-stopped
    networks:
      - knowbase-net

  celery-worker:
    <<: *backend-base
    command: celery -A app.tasks.celery_app worker -l info -c 4
    ports: []                        # 不暴露端口
    healthcheck:
      test: ["CMD", "celery", "-A", "app.tasks.celery_app", "inspect", "ping", "-d", "celery@$$HOSTNAME"]
      interval: 30s
      timeout: 10s
      retries: 2
      start_period: 20s

  celery-beat:
    <<: *backend-base
    command: celery -A app.tasks.celery_app beat -l info
    ports: []

  nginx:
    image: nginx:alpine
    depends_on:
      backend:
        condition: service_healthy
    restart: unless-stopped
    networks:
      - knowbase-net

networks:
  knowbase-net:
    driver: bridge
```

#### 7.4.4 docker-compose.dev.yml — 开发环境覆盖

开发环境仅覆盖差异项：开端口、挂载源码、热重载、宽松资源限制。

```yaml
# docker-compose.dev.yml
# 开发环境覆盖 — 与 docker-compose.yml 合并生效
# 启动: docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

version: '3.8'

services:
  backend:
    env_file:
      - .env
      - .env.dev
    ports:
      - "8000:8000"
      - "5678:5678"          # debugpy 远程调试端口
    volumes:
      - ./backend:/app       # bind mount 源码，hot reload
      - ./data/logs:/data/logs
      - ./data/models:/data/models
    environment:
      - DEBUG=true
      - LOG_LEVEL=DEBUG
      - RELOAD=true          # uvicorn --reload
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 512M

  celery-worker:
    env_file:
      - .env
      - .env.dev
    volumes:
      - ./backend:/app       # bind mount 源码
      - ./data/logs:/data/logs
      - ./data/models:/data/models
    environment:
      - DEBUG=true
      - LOG_LEVEL=DEBUG

  celery-beat:
    env_file:
      - .env
      - .env.dev
    volumes:
      - ./backend:/app
    environment:
      - DEBUG=true

  nginx:
    ports:
      - "80:80"
    volumes:
      - ./docker/nginx/nginx.dev.conf:/etc/nginx/conf.d/default.conf:ro
    # 开发环境下，nginx 代理到 Vite dev server (port 3000) 和 backend (port 8000)

  # 开发环境额外服务：前端独立容器
  frontend:
    image: node:20-alpine
    working_dir: /app
    volumes:
      - ./frontend:/app
    ports:
      - "3000:3000"
    command: sh -c "npm install && npm run dev -- --host 0.0.0.0"
    environment:
      - VITE_API_BASE_URL=http://localhost/api/v1
    depends_on:
      - backend
    networks:
      - knowbase-net

  # 开发环境数据库端口暴露（方便本地工具直连调试）
  postgres:
    ports:
      - "5432:5432"

  redis:
    ports:
      - "6379:6379"

  minio:
    ports:
      - "9000:9000"
      - "9001:9001"
```

#### 7.4.5 docker-compose.prod.yml — 生产环境覆盖

生产环境强调安全加固、资源限制、日志轮转。

```yaml
# docker-compose.prod.yml
# 生产环境覆盖 — 与 docker-compose.yml 合并生效
# 启动: docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

version: '3.8'

services:
  backend:
    env_file:
      - .env
      - .env.prod
    # 不暴露端口 — 仅通过 nginx 内部网络访问
    ports: []
    environment:
      - DEBUG=false
      - LOG_LEVEL=INFO
      - RELOAD=false
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
    deploy:
      resources:
        limits:
          memory: 8G
          cpus: '4'
        reservations:
          memory: 2G
          cpus: '1'
    logging:
      driver: "json-file"
      options:
        max-size: "50m"
        max-file: "10"

  celery-worker:
    env_file:
      - .env
      - .env.prod
    environment:
      - DEBUG=false
      - LOG_LEVEL=INFO
    command: celery -A app.tasks.celery_app worker -l info -c 8
    deploy:
      resources:
        limits:
          memory: 4G
          cpus: '2'
        reservations:
          memory: 1G
          cpus: '0.5'

  celery-beat:
    env_file:
      - .env
      - .env.prod
    environment:
      - DEBUG=false

  nginx:
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./docker/nginx/nginx.prod.conf:/etc/nginx/conf.d/default.conf:ro
      - ./data/certbot/conf:/etc/letsencrypt:ro   # SSL 证书
      - ./data/certbot/www:/var/www/certbot
      - ./frontend/dist:/usr/share/nginx/html:ro   # 前端构建产物
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "5"

  # 生产环境不暴露基础设施端口
  postgres:
    ports: []
    deploy:
      resources:
        limits:
          memory: 4G
        reservations:
          memory: 1G

  redis:
    ports: []
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 256M

  minio:
    ports: []
    deploy:
      resources:
        limits:
          memory: 2G

  milvus:
    ports: []
    deploy:
      resources:
        limits:
          memory: 8G
        reservations:
          memory: 2G
```

#### 7.4.6 多阶段 Dockerfile

Backend 使用一个 Dockerfile 同时满足开发和生产：

```dockerfile
# docker/backend/Dockerfile
# 多阶段构建：开发环境 / 生产环境 共用

# ============ Stage 1: 基础依赖 ============
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    libgl1-mesa-glx \       # OpenCV (PaddleOCR 依赖)
    libgomp1 \              # PaddleOCR 依赖
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先复制依赖文件，利用 Docker 缓存层
COPY backend/pyproject.toml backend/requirements.txt* ./

# ============ Stage 2a: 开发依赖 ============
FROM base AS dev-deps
RUN pip install -e ".[dev]" || pip install -r requirements.txt
# 开发环境包含: pytest, debugpy, black, ruff, mypy

# ============ Stage 2b: 生产依赖 ============
FROM base AS prod-deps
RUN pip install --no-deps . || pip install -r requirements.txt

# ============ Stage 3: 最终镜像 ============
FROM base AS final

ARG ENV=dev
ENV ENVIRONMENT=${ENV}

# 根据 ENV 选择依赖
COPY --from=dev-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
# 如果是生产，后续覆盖:
# COPY --from=prod-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages

COPY backend/ .

# 首次启动时下载 BGE-M3 模型（如果模型目录为空）
COPY scripts/download_models.py /app/scripts/
RUN python /app/scripts/download_models.py || echo "Models will be downloaded on first start"

COPY docker/backend/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 7.4.7 环境变量选择与 Makefile

```makefile
# Makefile — 统一操作入口

.PHONY: dev prod staging up down logs test backup

# ======== 开发环境 ========
dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build

dev-down:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml down

dev-logs:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml logs -f

dev-restart:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml restart backend celery-worker

# ======== 预发布环境 ========
staging:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.staging up -d --build

# ======== 生产环境 ========
prod:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.prod up -d --build

prod-down:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down

prod-logs:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f

prod-scale:
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --scale celery-worker=4

# ======== 通用操作 ========
# 测试（在任何环境执行）
test:
	cd backend && pytest tests/ -v --cov=app --cov-report=term-missing
	cd frontend && npm test -- --coverage

# 数据库迁移
migrate:
	docker compose -f docker-compose.yml -f docker-compose.$${ENV:-dev}.yml exec backend alembic upgrade head

# 备份
backup:
	bash scripts/backup.sh

# 查看所有服务健康状态
health:
	curl -s http://localhost:8000/api/v1/health/readiness | python -m json.tool
```

#### 7.4.8 环境差异对比总表

| 配置项 | 开发 (dev) | 预发布 (staging) | 生产 (prod) |
|--------|-----------|-----------------|-------------|
| **DEBUG** | true | false | false |
| **LOG_LEVEL** | DEBUG | INFO | INFO |
| **Backend 端口** | 暴露 8000 + 5678 | 仅内部 | 仅内部 |
| **DB/Redis/MinIO 端口** | 暴露（直连调试） | 不暴露 | 不暴露 |
| **前端服务** | 独立 Vite dev server (:3000) | Nginx serve 构建产物 | Nginx serve 构建产物 |
| **源码挂载** | bind mount (hot reload) | 镜像内置 | 镜像内置 |
| **uvicorn workers** | 1 + --reload | 2 | 4 |
| **celery concurrency** | 2 | 4 | 8 |
| **Backend 内存限制** | 2G | 4G | 8G |
| **SSL** | 无 | 可选 | 强制 Let's Encrypt |
| **健康检查间隔** | 宽松（30s） | 标准（15s） | 标准（15s） |
| **depends_on 条件** | service_started | service_healthy | service_healthy |
| **日志驱动** | 终端输出 | json-file, 50MB×5 | json-file, 50MB×10 |
| **重启策略** | unless-stopped | unless-stopped | always |
| **.env 文件** | .env + .env.dev | .env + .env.staging | .env + .env.prod |
| **Git 管理** | .env.dev 提交 | .env.staging 不提交 | .env.prod 不提交 |

#### 7.4.9 一键启动流程

```
新开发者入职:
  1. git clone <repo>
  2. cp .env.example .env.dev        # 开发环境已有预配置模板
  3. make dev                        # 一键启动全套开发环境
  4. 访问 http://localhost:3000      # 前端 Vite dev server
  5. 访问 http://localhost:8000/docs # 后端 Swagger API 文档

运维部署生产:
  1. git clone <repo>
  2. 从密码管理工具获取 .env.prod，放入项目根目录
  3. 填充 ./data/models/ 本地模型文件
  4. make prod                       # 一键启动全套生产环境
  5. 配置 SSL 证书（certbot）
  6. 访问 https://<domain>/docs      # 验证 API 正常

数据迁移:
  1. 停止目标环境服务
  2. cp -r ./data/ /backup/data-$(date +%Y%m%d)/
  3. 在新机器上恢复 data 目录
  4. make prod                       # 启动
```

---

## 8. 多语言支持设计

### 8.1 设计原则

系统需要平等地支持中文和英文文档的**解析、分块、索引、检索和问答**。核心原则：

- **自动检测**：上传文档时自动识别语言，用户提问时自动检测语言
- **差异处理**：中英文在分块策略、分词方式、检索优化上采用不同路径
- **统一语义空间**：BGE-M3 将中英文映射到同一向量空间，跨语言检索天然支持
- **语言感知回答**：根据用户提问语言自动选择 Prompt 模板，确保回答语言与提问一致

### 8.2 语言检测

#### 8.2.1 文档上传时

使用 **fasttext-langdetect**（基于 Facebook fastText 模型，检测准确率 > 99%）自动检测文档语言：

```
检测流程：
  1. 文档解析 → 提取纯文本
  2. 分段采样（取前 50 段，每段 200 字符）
  3. 每段独立检测 → 投票决定最终语言标签
  4. 结果写入 documents.language 字段：zh | en | mixed
```

| 检测结果 | 条件 | 处理方式 |
|---------|------|---------|
| `zh` | ≥ 80% 段落为中文 | 使用中文分块策略 |
| `en` | ≥ 80% 段落为英文 | 使用英文分块策略 |
| `mixed` | 中英文段落占比均在 20%-80% | 段落级分别处理，分块时逐段判断语言 |

#### 8.2.2 用户提问时

使用轻量级 `langdetect` 库实时检测 query 语言，延迟 < 1ms：

```python
# language_service.py
from langdetect import detect

def detect_query_language(query: str) -> str:
    """检测用户查询语言，返回 'zh' | 'en'"""
    try:
        return detect(query)
    except:
        return 'zh'  # 默认中文
```

检测结果用于：
- 选择对应的 system prompt 模板
- 确定 Reranker 的输入语言参数（BGE-Reranker 支持 `lang` 参数）
- 回答生成时告知 LLM 期望的输出语言

### 8.3 分块策略（语言维度）

#### 8.3.1 分块差异对比

| 差异维度 | 英文 | 中文 |
|---------|------|------|
| **词边界** | 空格天然分隔 | 无空格，需要分词 |
| **Token 密度** | 1 token ≈ 0.75 词 ≈ 4 字符 | 1 汉字 ≈ 1.5~2 tokens |
| **句子边界** | `.` `!` `?` + 空格 | `。` `！` `？` |
| **段落结构** | 空行分隔为主 | 缩进/空行混合 |
| **默认 chunk_size** | 500 字符（~125 tokens） | 800 字符（~500 tokens） |
| **最小 chunk_size** | 100 字符 | 150 字符 |
| **overlap** | 50 字符 | 100 字符 |

#### 8.3.2 英文分块流程

```
原始文本
  → spaCy en_core_web_sm 句子分割 (sentencizer)
  → 按句子边界累积至 target_chunk_size (500 chars)
  → 在句子边界处截断（不切分句子）
  → overlap: 前一个 chunk 最后 1-2 句
  → Porter Stemmer 词干提取（存入 metadata，原始文本保留）
  → NLTK stopwords 过滤（索引时加权，不删除）
```

#### 8.3.3 中文分块流程

```
原始文本
  → 正则分割句子：按 。！？；\n 作为分隔符
  → 按句子边界累积至 target_chunk_size (800 chars)
  → 在标点处截断（不切分句子）
  → overlap: 前一个 chunk 最后 2-3 句
  → jieba 分词提取关键词（存入 metadata）
  → 保留原始文本不做停止词过滤（中文停止词歧义大）
```

#### 8.3.4 混合文档（mixed）分块流程

```
原始文本
  → 先按段落分割（\n\n）
  → 逐段检测语言 (fasttext)
  → 中文段落 → 中文分块管道
  → 英文段落 → 英文分块管道
  → 同一段落内不混用策略
  → 每个 chunk 标注 language 字段
```

#### 8.3.5 配置示例

```python
# config.py 全局默认配置
CHUNK_CONFIG = {
    "zh": {
        "chunk_size": 800,       # 字符
        "chunk_overlap": 100,
        "min_chunk_size": 150,
        "separators": ["。", "！", "？", "；", "\n", "；"],
    },
    "en": {
        "chunk_size": 500,
        "chunk_overlap": 50,
        "min_chunk_size": 100,
        "separators": ["\n\n", "\n", ". ", "! ", "? ", "; "],
    },
    "mixed": {
        "strategy": "paragraph",  # 段落级分别处理
        "fallback": "zh",         # 无法判断时默认中文策略
    },
}
```
知识库创建时可覆盖上述默认值，存入 `knowledge_bases.chunk_config` JSONB 字段。

### 8.4 BM25 分词

混合检索（向量 + BM25）对中文效果严重依赖分词器。设计如下：

#### 8.4.1 Milvus 侧中文分词

Milvus 2.4 内置 jieba 分词器，建 Collection 时指定：

```json
{
  "field_name": "chunk_text",
  "analyzer": "jieba",
  "enable_match": true,
  "enable_analyze": true
}
```

检索时 Milvus 自动对查询文本执行 jieba 分词后做 BM25 匹配。

#### 8.4.2 英文侧

英文 BM25 依赖空格分词即可工作良好，额外配置：
- **stopwords 过滤**：使用 NLTK 英文停用词表，索引时加权（不对停用词建倒排索引）
- **词干提取**：Porter Stemmer 词干化，检索时同样词干化匹配

#### 8.4.3 PostgreSQL 辅助中文全文搜索（可选）

对于需要 SQL 级全文搜索场景（如日志搜索），可启用 `zhparser` 扩展：

```sql
CREATE EXTENSION zhparser;
CREATE TEXT SEARCH CONFIGURATION chinese (PARSER = zhparser);
ALTER TEXT SEARCH CONFIGURATION chinese ADD MAPPING FOR n,v,a,i,e,l WITH simple;
```

### 8.5 Prompt 模板（语言感知）

#### 8.5.1 默认模板

系统内置中英文各一套默认 Prompt 模板，管理员可在对话模型管理中自定义覆盖。

**中文默认模板：**
```
你是一个企业知识库问答助手。请根据以下参考资料回答用户问题。

参考文档：
{context}

对话历史：
{history}

用户问题：{question}

回答规则：
1. 仅根据参考资料回答，不要编造信息
2. 如果参考资料中没有相关信息，请明确回复："抱歉，知识库中暂未找到相关资料，无法解答您的问题。"
3. 回答时注明引用来源（文档名和段落）
4. 使用中文回答
```

**英文默认模板：**
```
You are an enterprise knowledge base Q&A assistant. Answer the user's question based on the provided reference materials.

Reference Documents:
{context}

Conversation History:
{history}

User Question: {question}

Guidelines:
1. Answer based solely on the reference materials. Do not fabricate information.
2. If no relevant information is found in the references, explicitly state: "Sorry, no relevant information was found in the knowledge base to answer your question."
3. Cite sources (document name and excerpt) in your answers.
4. Respond in English.
```

#### 8.5.2 模板选择逻辑

```python
# rag_service.py
def select_prompt_template(query_lang: str, kb_langs: list[str]) -> str:
    """
    选择 Prompt 模板：
    1. 优先使用与 query 语言一致的模板
    2. 如果所有引用的知识库文档都是同一种语言，考虑用该语言回答
    3. 混合场景下用 query 语言
    """
    if query_lang == "zh":
        return "default_zh"
    elif query_lang == "en":
        return "default_en"
    else:
        return "default_zh"  # fallback
```

#### 8.5.3 混合语言检索场景

当用户用中文提问但检索到的文档片段包含英文时：
- 模板中加入 `{context}` 保持原文不变
- 要求 LLM 以 query 语言回答（中文提问 → 中文回答）
- 引用来源保留原始语言

### 8.6 模型选型推荐

模型管理界面标注每个模型的 `supported_langs` 属性，帮助管理员选择合适模型。

| 用途 | 本地模型（推荐） | 云端模型（备选） | 语言能力 |
|------|-----------------|------------------|---------|
| 对话 LLM | Qwen2.5-14B-Instruct | GPT-4o / Claude 3.5 | 中英双语 |
| 对话 LLM | DeepSeek-V3 | — | 中英双语 |
| 对话 LLM | Qwen2.5-7B-Instruct | — | 中英双语（轻量级备选） |
| Embedding | BGE-M3 | text-embedding-3-large | 多语言统一空间 |
| Reranker | BGE-Reranker-v2-m3 | Cohere Rerank v3 | 多语言交叉编码 |
| 多模态 | Qwen2.5-VL-7B | GPT-4o | 中英双语图文理解 |

### 8.7 各组件多语言能力总结

```
                    ┌──────────────┬──────────────┬──────────────┐
                    │     中文     │     英文     │   混合文档    │
    ┌───────────────┼──────────────┼──────────────┼──────────────┤
    │ 文档解析      │      ✅      │      ✅      │      ✅      │
    │ 语言检测      │      ✅      │      ✅      │      ✅      │
    │ 分块          │  jieba+标点  │ spaCy+标点   │  段落级分治   │
    │ OCR           │      ✅      │      ✅      │      ✅      │
    │ Embedding     │      ✅      │      ✅      │  统一空间     │
    │ BM25          │  jieba分词   │ 空格+词干    │  分块级分词   │
    │ 向量检索      │      ✅      │      ✅      │  跨语言召回   │
    │ Reranker      │      ✅      │      ✅      │      ✅      │
    │ Prompt        │   中文模板   │   英文模板   │  query语言   │
    │ LLM回答       │      ✅      │      ✅      │  自动切换     │
    └───────────────┴──────────────┴──────────────┴──────────────┘
```

---

## 9. 健康检查与状态监控

### 9.1 概述

系统健康监控分为 **三层**，分别服务于不同场景：

```
┌─────────────────────────────────────────────────────────────┐
│                      运维监控层                              │
│  外部监控系统 (Prometheus / Zabbix / 自定义脚本)              │
│  周期性拉取指标，触发告警通知                                  │
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTP GET 定时拉取
┌───────────────────────────▼─────────────────────────────────┐
│                    应用健康 API 层                            │
│  /health (Liveness)  /health/readiness  /health/metrics      │
└───────────────────────────┬─────────────────────────────────┘
                            │ 内部检测
┌───────────────────────────▼─────────────────────────────────┐
│                    服务依赖层                                 │
│  PostgreSQL  Redis  Milvus  MinIO  Celery  LLM Models        │
└─────────────────────────────────────────────────────────────┘

三层健康检查定位：

  Liveness（存活）     → "进程还活着吗？"         → 容器编排重启决策
  Readiness（就绪）    → "能处理请求了吗？"        → 负载均衡流量切换
  Metrics（指标）      → "运行得怎么样？"          → 监控告警 & 容量规划
```

### 9.2 健康检查 API 详细设计

#### 9.2.1 Liveness — `GET /api/v1/health`

最轻量检查，仅确认进程存活，**不检查任何外部依赖**。响应时间 < 10ms。

```
请求：GET /api/v1/health
认证：无

响应 200：
{
  "status": "ok",
  "app": "KnowBase",
  "version": "1.0.0",
  "timestamp": "2026-07-18T10:30:00Z",
  "uptime_seconds": 3600.5
}
```

适用场景：Kubernetes livenessProbe / Docker healthcheck / 负载均衡器心跳。

#### 9.2.2 Readiness — `GET /api/v1/health/readiness`

检查所有外部依赖的连通性和可用性，返回每个组件的健康状态。响应时间依赖最慢的组件检测，超时上限 5s。

```
请求：GET /api/v1/health/readiness
认证：无

响应 200（全部健康）：
{
  "status": "healthy",
  "timestamp": "2026-07-18T10:30:00Z",
  "checks": {
    "database":    { "status": "up", "latency_ms": 2.3 },
    "redis":       { "status": "up", "latency_ms": 1.1 },
    "milvus":      { "status": "up", "latency_ms": 8.7 },
    "minio":       { "status": "up", "latency_ms": 5.2 },
    "celery":      { "status": "up", "active_workers": 2 },
    "disk_space":  { "status": "up", "free_gb": 420, "used_percent": 16 }
  }
}

响应 503（部分不健康）：
{
  "status": "degraded",
  "timestamp": "2026-07-18T10:30:00Z",
  "checks": {
    "database":    { "status": "up", "latency_ms": 2.1 },
    "redis":       { "status": "up", "latency_ms": 1.0 },
    "milvus":      { "status": "down", "error": "Connection timeout after 5s" },
    "minio":       { "status": "up", "latency_ms": 4.8 },
    "celery":      { "status": "up", "active_workers": 2 },
    "disk_space":  { "status": "up", "free_gb": 420, "used_percent": 16 }
  }
}
```

#### 9.2.3 各依赖检测逻辑

| 依赖 | 检测方式 | 超时 | 健康判定 |
|------|---------|------|---------|
| **PostgreSQL** | `SELECT 1` | 3s | 查询成功 + 延迟 < 1s |
| **Redis** | `PING` | 2s | 返回 `PONG` |
| **Milvus** | `list_collections()` | 5s | 返回列表（含 text_chunks, image_chunks） |
| **MinIO** | `bucket_exists(bucket_name)` | 5s | bucket 存在且可访问 |
| **Celery** | `celery.control.ping()` | 3s | 至少 1 个 worker 响应 |
| **磁盘空间** | `os.statvfs(data_path)` | 不适用 | 可用空间 > 告警阈值 (默认 10%) |

实现结构：

```python
# api/v1/health.py

from dataclasses import dataclass
from typing import Optional
import time

@dataclass
class HealthCheckResult:
    status: str        # "up" | "down"
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    extra: dict = {}   # 额外信息 (如 active_workers, free_gb 等)

async def check_database() -> HealthCheckResult:
    ...

async def check_redis() -> HealthCheckResult:
    ...

async def check_milvus() -> HealthCheckResult:
    ...

async def check_minio() -> HealthCheckResult:
    ...

async def check_celery() -> HealthCheckResult:
    ...

def check_disk_space() -> HealthCheckResult:
    ...

# 依赖检查注册表
READINESS_CHECKS = {
    "database":  check_database,
    "redis":     check_redis,
    "milvus":    check_milvus,
    "minio":     check_minio,
    "celery":    check_celery,
    "disk_space": check_disk_space,
}
```

#### 9.2.4 Metrics — `GET /api/v1/health/metrics`

暴露系统运行指标，供外部监控系统（Prometheus、自定义脚本等）拉取。

```
请求：GET /api/v1/health/metrics
认证：Basic Auth（运维账号） 或 IP 白名单

响应 200：
{
  "timestamp": "2026-07-18T10:30:00Z",
  "uptime_seconds": 3600.5,
  "system": {
    "cpu_percent": 23.5,
    "memory_used_mb": 2048,
    "memory_total_mb": 8192,
    "memory_percent": 25.0,
    "open_file_descriptors": 128,
    "thread_count": 24
  },
  "storage": {
    "minio_total_gb": 500,
    "minio_used_gb": 80,
    "minio_used_percent": 16.0,
    "postgres_total_gb": 100,
    "postgres_used_gb": 2.3,
    "milvus_total_gb": 200,
    "milvus_used_gb": 15.0,
    "data_disk_free_gb": 420,
    "data_disk_used_percent": 16.0
  },
  "application": {
    "active_users": 12,
    "active_conversations": 8,
    "pending_documents": 3,
    "processing_documents": 1,
    "failed_documents": 0,
    "total_documents": 1560,
    "total_chunks": 89420,
    "requests_last_minute": 45,
    "requests_last_hour": 2300,
    "avg_response_ms": 120,
    "p95_response_ms": 450,
    "error_rate_last_hour": 0.002
  },
  "models": {
    "healthy": 3,
    "unhealthy": 0,
    "unknown": 1,
    "details": [
      {
        "name": "Qwen2.5-14B",
        "category": "llm",
        "status": "healthy",
        "call_count_today": 150,
        "avg_latency_ms": 2300,
        "error_rate": 0.01
      }
    ]
  },
  "connections": {
    "db_pool_size": 20,
    "db_pool_used": 5,
    "redis_connected_clients": 8,
    "celery_active_tasks": 2,
    "celery_queued_tasks": 5
  }
}
```

#### 9.2.5 Metrics 采集机制

| 指标类别 | 来源 | 采集方式 |
|---------|------|---------|
| **系统资源** | `psutil` | 实时读取 `/proc` |
| **存储使用** | MinIO Admin API + `os.statvfs` | 实时查询 |
| **请求统计** | Redis 计数器 + 滑动窗口 | 中间件写入，metrics 接口聚合读取 |
| **模型统计** | PostgreSQL `model_usage_stats` 表 | 查询汇总当天数据 |
| **文档状态** | PostgreSQL `documents` 表 `GROUP BY status` | 实时查询 |
| **连接池** | SQLAlchemy `pool.size()` / `pool.overflow()` | 实时读取 |
| **Celery** | `celery.control.inspect()` | 实时查询 |

### 9.3 容量告警机制

#### 9.3.1 告警阈值定义

```python
# config.py
CAPACITY_ALERT_THRESHOLDS = {
    "data_disk_used_percent": {
        "warning": 70,   # 黄色告警：使用率 > 70%
        "critical": 85,  # 红色告警：使用率 > 85%
    },
    "memory_used_percent": {
        "warning": 80,
        "critical": 90,
    },
    "minio_used_percent": {
        "warning": 70,
        "critical": 85,
    },
    "kb_storage_used_percent": {
        "warning": 80,   # 单知识库存储使用率
        "critical": 95,
    },
    "error_rate_last_hour": {
        "warning": 0.01,   # 错误率 > 1%
        "critical": 0.05,  # 错误率 > 5%
    },
    "failed_document_count": {
        "warning": 10,     # 失败文档数 > 10
        "critical": 50,
    },
    "model_unhealthy_count": {
        "warning": 1,      # 有模型不健康
        "critical": 0,     # 所有模型不健康 → 由模型健康检查任务直接处理
    },
}
```

#### 9.3.2 告警触发流程

```
                       ┌──────────────┐
                       │  定时任务     │
                       │ (每5分钟)     │
                       └──────┬───────┘
                              │
              ┌───────────────▼───────────────┐
              │  metrics_collector_task       │
              │  1. 采集所有容量指标           │
              │  2. 与 THRESHOLDS 对比         │
              │  3. 写入 capacity_alerts 表    │
              └───────────────┬───────────────┘
                              │
                    ┌─────────▼─────────┐
                    │  是否触发阈值?     │
                    └────┬─────────┬────┘
                         │ Yes     │ No → 结束
                         │         │
              ┌──────────▼──┐  ┌───▼──────────┐
              │ Warning 级别│  │ Critical 级别  │
              │ 写日志      │  │ 写日志         │
              │ 可选: 通知  │  │ 写入 alert 表  │
              └─────────────┘  │ 管理面板红点   │
                               │ (可选) Webhook │
                               └──────────────┘
```

#### 9.3.3 告警记录表

```sql
CREATE TABLE capacity_alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_type      VARCHAR(64) NOT NULL,      -- disk_usage | memory_usage | error_rate | model_unhealthy
    level           VARCHAR(16) NOT NULL,       -- warning | critical
    metric_name     VARCHAR(64) NOT NULL,
    current_value   FLOAT NOT NULL,
    threshold_value FLOAT NOT NULL,
    message         TEXT,
    acknowledged    BOOLEAN DEFAULT FALSE,      -- 是否已确认
    acknowledged_by UUID REFERENCES users(id),
    resolved_at     TIMESTAMPTZ,               -- 指标恢复正常的时间
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_alerts_created ON capacity_alerts(created_at);
CREATE INDEX idx_alerts_type_level ON capacity_alerts(alert_type, level);
```

#### 9.3.4 前端告警展示

管理看板顶部区域增加告警提示条：

- **无告警**：绿色状态条 `✅ 系统运行正常`
- **Warning 级别**：橙色状态条 `⚠️ 磁盘使用率 72%，建议扩容`
- **Critical 级别**：红色状态条 `🔴 错误率 5.2% 超过临界值，请立即排查`

告警列表页：`GET /api/v1/health/alerts` — 分页展示历史告警，支持按级别/类型筛选、确认和查看详情。

### 9.4 模型健康检查

#### 9.4.1 完整流程

```
┌──────────────────────────────────────────────────────────────┐
│                  Celery Beat 定时调度                          │
│           每 MODEL_HEALTH_CHECK_INTERVAL_MINUTES 分钟          │
└───────────────────────────┬──────────────────────────────────┘
                            │ 触发
┌───────────────────────────▼──────────────────────────────────┐
│                health_check_tasks.py                          │
│                                                              │
│  for each enabled model:                                     │
│    ┌─────────────────────────────────────────┐               │
│    │ 1. 根据 category 选择检测方式：          │               │
│    │    LLM      → POST /chat/completions    │               │
│    │               (发送 "ping", 检查非空响应) │               │
│    │    Embedding→ POST /embeddings           │               │
│    │               (发送 "test" 文本)         │               │
│    │    Reranker → POST /rerank               │               │
│    │               (发送测试 query-doc pair)   │               │
│    │    Multimodal→ POST /chat/completions    │               │
│    │               (发送测试图片 base64)       │               │
│    └─────────────────────────────────────────┘               │
│                            │                                  │
│                ┌───────────▼───────────┐                      │
│                │    检测成功？          │                      │
│                └──────┬──────────┬─────┘                      │
│                     Yes         No                            │
│                      │          │                             │
│           ┌──────────▼──┐  ┌────▼──────────────┐              │
│           │ 重置 fail    │  │ fail_count += 1   │              │
│           │ count = 0    │  │ 更新 last_check   │              │
│           │ status=healthy│  │                    │              │
│           └──────────────┘  └────┬───────────────┘              │
│                                  │                             │
│                      ┌───────────▼────────────┐                │
│                      │ fail_count >= 3 ?      │                │
│                      └──────────┬─────────────┘                │
│                               Yes │ No → 结束                  │
│                                  │                             │
│                      ┌───────────▼────────────┐                │
│                      │ status = "unhealthy"    │                │
│                      │ 写入 capacity_alerts   │                │
│                      │ 查找同类别默认模型      │                │
│                      │ 自动切换默认模型        │                │
│                      │ 记录审计日志            │                │
│                      └────────────────────────┘                │
└──────────────────────────────────────────────────────────────┘
```

#### 9.4.2 检测实现细节

```python
# tasks/health_check_tasks.py

import httpx
from celery_app import celery_app
from app.models.model_config import ModelConfig
from app.services.model_service import ModelService

@celery_app.task
def check_all_models_health():
    """定时任务：检查所有启用模型"""
    models = ModelConfig.query.filter_by(is_enabled=True).all()
    for model in models:
        check_single_model_health.delay(model.id)

@celery_app.task
def check_single_model_health(model_id: str):
    """检查单个模型连通性"""
    model = ModelConfig.query.get(model_id)
    checker = HEALTH_CHECKERS.get(model.category)
    if not checker:
        return

    is_healthy, error_msg = checker(model)

    service = ModelService()
    if is_healthy:
        service.reset_health(model)
    else:
        new_count = model.health_fail_count + 1
        service.update_health(model, fail_count=new_count)

        if new_count >= MODEL_HEALTH_FAIL_THRESHOLD:  # 3
            service.mark_unhealthy(model)
            service.auto_switch_to_default(model.category)
            service.create_alert(
                alert_type="model_unhealthy",
                level="critical",
                message=f"模型 {model.name} 连续 {new_count} 次检查失败: {error_msg}"
            )

def check_llm(model: ModelConfig) -> tuple[bool, str]:
    """LLM 检测：发送简短 ping 请求"""
    try:
        response = httpx.post(
            f"{model.api_base_url}/chat/completions",
            json={
                "model": model.model_name,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 5,
            },
            headers={"Authorization": f"Bearer {model.decrypt_api_key()}"},
            timeout=30,
        )
        data = response.json()
        if response.status_code == 200 and data.get("choices"):
            return True, ""
        return False, f"HTTP {response.status_code}: {data}"
    except Exception as e:
        return False, str(e)

def check_embedding(model: ModelConfig) -> tuple[bool, str]:
    """Embedding 检测：发送测试文本"""
    try:
        response = httpx.post(
            f"{model.api_base_url}/embeddings",
            json={
                "model": model.model_name,
                "input": "health check test",
            },
            headers={"Authorization": f"Bearer {model.decrypt_api_key()}"},
            timeout=30,
        )
        data = response.json()
        if response.status_code == 200 and data.get("data"):
            return True, ""
        return False, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)

def check_reranker(model: ModelConfig) -> tuple[bool, str]:
    """Reranker 检测：发送测试 query-doc pair"""
    try:
        response = httpx.post(
            f"{model.api_base_url}/rerank",
            json={
                "model": model.model_name,
                "query": "test query",
                "documents": ["test document content"],
            },
            headers={"Authorization": f"Bearer {model.decrypt_api_key()}"},
            timeout=30,
        )
        data = response.json()
        if response.status_code == 200 and data.get("results"):
            return True, ""
        return False, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)

HEALTH_CHECKERS = {
    "llm":        check_llm,
    "embedding":  check_embedding,
    "reranker":   check_reranker,
    "multimodal": check_llm,  # 多模态复用 LLM 检测逻辑
}
```

#### 9.4.3 故障自动切换流程

```
模型 A (非默认) 连续 3 次失败
  → 标记 unhealthy
  → 记录告警
  → 不影响其他用户（非默认模型仅影响选了它的用户）

模型 A (默认) 连续 3 次失败
  → 标记 unhealthy
  → 查找同类别其他 healthy 模型设为新的默认
  → 通知：前端对话页面弹提示 "模型 xxx 不可用，已自动切换至 yyy"
  → 如果同类别没有其他 healthy 模型 → 致命告警
```

#### 9.4.4 健康恢复机制

管理员修复模型后，可通过以下方式恢复：

- 手动触发：管理界面点击"重新检测"按钮
- 自动恢复：下一次定时健康检查通过后，`fail_count` 重置为 0，`health_status` 恢复为 `healthy`
- 告警自动 resolve：检测恢复后 `capacity_alerts.resolved_at` 自动填入时间戳

### 9.5 Docker 容器健康检查

每个容器配置原生 `healthcheck` 指令，Docker 层面即可感知服务状态。

```yaml
# docker-compose.yml 片段
services:

  postgres:
    image: postgres:15-alpine
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U knowbase"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 10s

  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  milvus:
    image: milvusdb/milvus:v2.4
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9091/healthz"]
      interval: 15s
      timeout: 10s
      retries: 3
      start_period: 30s

  minio:
    image: minio/minio:latest
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 15s
      timeout: 10s
      retries: 3

  backend:
    image: knowbase-backend:latest
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 15s
      timeout: 5s
      retries: 3
      start_period: 15s

  celery-worker:
    image: knowbase-backend:latest
    healthcheck:
      test: ["CMD", "celery", "-A", "app.tasks.celery_app", "inspect", "ping", "-d", "celery@$$HOSTNAME"]
      interval: 30s
      timeout: 10s
      retries: 2
      start_period: 20s

  nginx:
    image: nginx:alpine
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost/health"]
      interval: 15s
      timeout: 5s
      retries: 3
    depends_on:
      backend:
        condition: service_healthy
```

### 9.6 结构化日志规范

生产环境使用 `structlog` 输出 JSON 格式日志，便于 ELK / Loki 等日志系统采集和查询。

#### 9.6.1 日志格式

```json
{
  "timestamp": "2026-07-18T10:30:00.123Z",
  "level": "info",
  "logger": "knowbase.rag_service",
  "module": "rag_service",
  "request_id": "req_abc123",
  "user_id": "user_xyz",
  "action": "rag_query",
  "duration_ms": 2340,
  "detail": {
    "kb_ids": ["kb_001", "kb_002"],
    "model": "qwen2.5-14b",
    "top_k": 5,
    "retrieved_chunks": 8,
    "reranked_chunks": 3,
    "token_usage": {"prompt": 1200, "completion": 350}
  }
}
```

#### 9.6.2 日志级别规范

| 级别 | 使用场景 |
|------|---------|
| `DEBUG` | 开发环境详细调试信息 |
| `INFO` | 关键业务流程节点：用户登录、文档上传、对话请求、模型切换 |
| `WARNING` | 可恢复异常：模型首次探测失败、文档处理重试、缓存击穿 |
| `ERROR` | 需要关注的错误：文档处理失败（3 次重试后）、模型不可用、外部依赖连接失败、权限校验失败 |
| `CRITICAL` | 影响系统可用性：数据库连接全部断开、磁盘空间耗尽、所有 LLM 模型不可用 |

#### 9.6.3 关键日志埋点

| 事件 | 级别 | 记录内容 |
|------|------|---------|
| 用户登录/登出 | INFO | user_id, ip, user_agent |
| 文档上传 | INFO | user_id, kb_id, filename, file_size, language |
| 文档处理完成 | INFO | doc_id, chunk_count, duration_ms |
| 文档处理失败 | ERROR | doc_id, retry_count, error |
| 对话请求 | INFO | user_id, conv_id, kb_ids, model |
| RAG 检索 | INFO | query_hash, kb_ids, vector_count, bm25_count, rrf_count |
| LLM 调用 | INFO | model, prompt_tokens, completion_tokens, duration_ms |
| 模型健康检测 | INFO/WARNING | model, status, fail_count |
| 模型自动切换 | WARNING | old_model, new_model, reason |
| 权限变更 | INFO | operator, target, old_perm, new_perm |
| 存储告警 | WARNING/ERROR | metric, current_value, threshold |
| 依赖连接失败 | ERROR | dependency, error, retry_count |

### 9.7 Nginx 健康检查代理

```nginx
# nginx.conf 健康检查相关配置

# 不记录 health 请求的 access log
location /api/v1/health {
    access_log off;
    proxy_pass http://backend:8000;
}

location /api/v1/health/readiness {
    access_log off;
    proxy_pass http://backend:8000;
}

location /api/v1/health/metrics {
    # 只允许内网访问
    allow 192.168.0.0/16;
    allow 10.0.0.0/8;
    allow 172.16.0.0/12;
    deny all;

    proxy_pass http://backend:8000;
}

# 用于 Docker healthcheck 的内部端点
location = /health {
    access_log off;
    proxy_pass http://backend:8000/api/v1/health;
}
```

### 9.8 文件变更总结

为支持本章健康监控功能，相比之前的架构设计，新增/变更以下内容：

| 变更项 | 说明 |
|--------|------|
| `services/health_service.py` | 新增：健康检查核心逻辑（依赖检测、指标采集、告警判断） |
| `tasks/metrics_collector.py` | 新增：Celery 定时采集容量指标的周期任务 |
| `api/v1/health.py` | 扩展：补充 Liveness/Readiness/Metrics 三级接口 + 告警列表接口 |
| `models/capacity_alert.py` | 新增：容量告警记录表 ORM 模型 |
| `schemas/health.py` | 新增：健康检查响应 Schema |
| `capacity_alerts` 表 | 新增：告警记录表 |
| `middleware/metrics.py` | 新增：请求计数和延迟统计中间件（写入 Redis） |
| `docker-compose.yml` | 扩展：每个服务添加 `healthcheck` 指令 |
| `nginx.conf` | 扩展：健康检查路由 + 内网 IP 白名单 |
| `.env` | 扩展：`CAPACITY_ALERT_WARNING_*` / `CAPACITY_ALERT_CRITICAL_*` 阈值系列参数 |

---

## 10. 持续集成、部署与发布流程

### 10.1 概述

系统采用 **GitHub Actions** 作为 CI/CD 平台，配合 Docker 容器化实现从代码提交到生产部署的全自动化流水线。核心原则：

- **一次构建，多处运行**：同一 Docker 镜像通过环境变量切换配置，从 dev → staging → prod 逐级晋升
- **测试左移**：lint 和单元测试在 PR 阶段即阻断，集成测试在合并后阻断
- **安全内建**：密钥扫描、依赖漏洞检查、镜像扫描在流水线中自动执行
- **可观测的部署**：每次发布生成 changelog、版本标签、部署通知

```
┌──────────────────────────────────────────────────────────────────────┐
│                         CI/CD 流水线全景                               │
│                                                                      │
│  PR 提交 ──→ [PR 流水线] ──→ 合并到 main ──→ [Staging 流水线]        │
│                                                  │                   │
│                                         手动审批 ──→ [生产发布流水线]  │
│                                                                      │
│  紧急修复 ──→ [Hotfix 流水线]（跳过 staging，审批后直达生产）           │
└──────────────────────────────────────────────────────────────────────┘
```

### 10.2 Git 分支策略

```
main（受保护分支，仅通过 PR 合并）
  │
  ├── develop（日常开发集成分支）
  │     ├── feature/xxx-xxx        # 功能分支
  │     ├── fix/xxx-xxx            # 修复分支
  │     └── refactor/xxx-xxx       # 重构分支
  │
  ├── release/1.2.0               # 发布准备分支（冻结 → 测试 → 合并到 main）
  │
  └── hotfix/xxx-xxx              # 紧急修复（从 main 拉出，修复后合并回 main + develop）
```

**分支命名规范**：`{type}/{ticket-id}-{short-desc}`，type 为 `feature | fix | refactor | docs | chore`

**保护规则**：
- `main` 分支：禁止直接 push，必须通过 PR，至少 1 人 Code Review 审批，所有 CI 检查通过
- `develop` 分支：禁止直接 push，建议通过 PR（可放宽为 self-approve）

### 10.3 PR 流水线

每次 PR 提交和更新时自动触发，**必须在合并前全部通过**。

```
┌──────────────────────────────────────────────────────────────┐
│                      PR 流水线 (pull_request)                  │
│                                                              │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐  │
│  │ 1. Lint  │──→│ 2. Test  │──→│ 3. Build │──→│ 4. Scan  │  │
│  │  & Type  │   │  (Unit)  │   │  Check   │   │  (SAST)  │  │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘  │
│      3min           5min           4min           2min        │
│                                                              │
│  总计约 14 分钟                                              │
└──────────────────────────────────────────────────────────────┘
```

#### 阶段详情

**Stage 1 — Lint & Type Check**
```yaml
# .github/workflows/pr.yml (片段)
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # Backend
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install ruff mypy
      - run: ruff check backend/ --format github
      - run: mypy backend/ --strict

      # Frontend
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: npm ci
        working-directory: frontend/
      - run: npx tsc --noEmit
        working-directory: frontend/
      - run: npx eslint src/ --max-warnings 0
        working-directory: frontend/
```

**Stage 2 — Unit Test**
```yaml
  test:
    needs: lint
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_knowbase
        ports: [5432:5432]
      redis:
        image: redis:7-alpine
        ports: [6379:6379]

    steps:
      - uses: actions/checkout@v4

      # Backend tests
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -e ".[dev]"
        working-directory: backend/
      - run: pytest tests/unit/ -v --cov=app --cov-report=xml --junitxml=junit.xml
        working-directory: backend/
        env:
          POSTGRES_HOST: localhost
          REDIS_HOST: localhost
          MILVUS_HOST: ${{ 'skip' }}  # Milvus 太重，Unit test 用 mock

      # Frontend tests
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: npm ci && npm test -- --coverage
        working-directory: frontend/

      # 上传覆盖率
      - uses: codecov/codecov-action@v4
        with:
          files: backend/coverage.xml,frontend/coverage/coverage-final.json
          flags: unittests
```

**Stage 3 — Build Check**
```yaml
  build-check:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -f docker/backend/Dockerfile -t knowbase-backend:pr-${{ github.sha }} .
      - run: docker build -f docker/backend/Dockerfile --build-arg ENV=prod -t knowbase-backend:pr-prod-${{ github.sha }} .
      # 验证镜像可以正常启动
      - run: |
          docker run --rm -d --name test-backend knowbase-backend:pr-${{ github.sha }}
          sleep 5
          docker exec test-backend curl -f http://localhost:8000/api/v1/health
          docker stop test-backend
```

**Stage 4 — Security Scan**
```yaml
  sast:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      # 密钥扫描 — 防止 API Key / Password 提交到代码
      - uses: gitleaks/gitleaks-action@v2

      # Python 依赖漏洞检查
      - run: pip install safety && safety check -r backend/requirements.txt

      # npm 依赖漏洞检查
      - run: npm audit --audit-level=high
        working-directory: frontend/
```

### 10.4 Staging 集成流水线

PR 合并到 `main` 后自动触发。包含集成测试，并自动部署到 staging 环境。

```
┌────────────────────────────────────────────────────────────────┐
│                  Staging 集成流水线 (push to main)               │
│                                                                │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐    │
│  │ 1. Test  │──→│ 2. Build │──→│ 3. Deploy│──→│ 4. E2E   │    │
│  │(Integr.) │   │  & Push  │   │  Staging │   │  Test    │    │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘    │
│      8min           5min           2min          6min           │
│                                                                │
│  总计约 21 分钟                                                │
└────────────────────────────────────────────────────────────────┘
```

```yaml
# .github/workflows/staging.yml
name: Staging Deploy

on:
  push:
    branches: [main]
    paths-ignore: ['docs/**', '*.md']

jobs:
  integration-test:
    runs-on: ubuntu-latest
    services:
      postgres: { ... }
      redis: { ... }
      minio: { ... }
      # Milvus standalone 用于集成测试
      milvus:
        image: milvusdb/milvus:v2.4
        ...
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e ".[dev]"
      - run: pytest tests/integration/ -v --cov=app --cov-report=xml
        env:
          MILVUS_HOST: localhost
          MINIO_ENDPOINT: localhost:9000

  build-and-push:
    needs: integration-test
    runs-on: ubuntu-latest
    outputs:
      image_tag: ${{ steps.meta.outputs.version }}
    steps:
      - uses: actions/checkout@v4

      # 生成版本标签
      - id: meta
        run: |
          SHORT_SHA=$(git rev-parse --short=7 HEAD)
          echo "version=staging-$(date +%Y%m%d)-${SHORT_SHA}" >> $GITHUB_OUTPUT

      # 构建并推送到私有镜像仓库
      - uses: docker/login-action@v3
        with:
          registry: ${{ vars.DOCKER_REGISTRY }}
          username: ${{ vars.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      - uses: docker/build-push-action@v5
        with:
          context: .
          file: docker/backend/Dockerfile
          build-args: ENV=prod
          push: true
          tags: |
            ${{ vars.DOCKER_REGISTRY }}/knowbase-backend:${{ steps.meta.outputs.version }}
            ${{ vars.DOCKER_REGISTRY }}/knowbase-backend:staging-latest

      # 前端构建并打包为 nginx 镜像
      - uses: docker/build-push-action@v5
        with:
          context: ./frontend
          file: ./frontend/Dockerfile
          push: true
          tags: |
            ${{ vars.DOCKER_REGISTRY }}/knowbase-frontend:${{ steps.meta.outputs.version }}
            ${{ vars.DOCKER_REGISTRY }}/knowbase-frontend:staging-latest

  deploy-staging:
    needs: build-and-push
    runs-on: ubuntu-latest
    environment: staging  # GitHub Environment — 需审批人，记录部署历史
    steps:
      - name: Deploy to Staging Server
        run: |
          ssh deploy@staging.knowbase.internal "
            cd /opt/knowbase &&
            docker compose -f docker-compose.yml -f docker-compose.prod.yml pull &&
            docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --remove-orphans &&
            docker compose ps
          "

  e2e-test:
    needs: deploy-staging
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      - run: npm ci && npx playwright install --with-deps
        working-directory: frontend/
      - run: npx playwright test
        working-directory: frontend/
        env:
          BASE_URL: https://staging.knowbase.internal
      - uses: actions/upload-artifact@v4
        if: failure()
        with:
          name: playwright-traces
          path: frontend/test-results/
```

### 10.5 生产发布流水线

**手动触发** + **审批门**，从 `main` 分支发布。使用 GitHub Environments 实现审批和部署保护。

```
┌─────────────────────────────────────────────────────────────────────┐
│                    生产发布流水线 (workflow_dispatch)                 │
│                                                                     │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐         │
│  │1. 手动   │──→│2. Build  │──→│3. Approve│──→│4. Deploy │         │
│  │  触发    │   │  & Push  │   │  Gate    │   │  Prod    │         │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘         │
│                     6min         ⌛等待审批        3min              │
│                                                                     │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐                        │
│  │5. Smoke  │──→│6. Create │──→│7. Notify │                        │
│  │  Test    │   │  Release │   │  & Done  │                        │
│  └──────────┘   └──────────┘   └──────────┘                        │
│      2min           1min           自动                              │
│                                                                     │
│  总计约 12 分钟 + 审批等待时间                                       │
└─────────────────────────────────────────────────────────────────────┘
```

```yaml
# .github/workflows/release.yml
name: Production Release

on:
  workflow_dispatch:
    inputs:
      version:
        description: '发布版本号 (如 1.2.0)'
        required: true
        type: string
      release_notes:
        description: 'Release Notes'
        type: string
      skip_staging_prod:
        description: '跳过 staging 推广（仅限紧急修复）'
        type: boolean
        default: false

jobs:
  verify-staging:
    if: ${{ !inputs.skip_staging_prod }}
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "确认 staging 环境已通过集成测试"
          curl -f https://staging.knowbase.internal/api/v1/health/readiness

  build-and-push:
    needs: [verify-staging]
    runs-on: ubuntu-latest
    outputs:
      image_tag: ${{ steps.meta.outputs.version }}
    steps:
      - uses: actions/checkout@v4

      - id: meta
        run: echo "version=${{ inputs.version }}" >> $GITHUB_OUTPUT

      - uses: docker/login-action@v3
        with:
          registry: ${{ vars.DOCKER_REGISTRY }}
          username: ${{ vars.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      - uses: docker/build-push-action@v5
        with:
          context: .
          file: docker/backend/Dockerfile
          build-args: ENV=prod
          push: true
          tags: |
            ${{ vars.DOCKER_REGISTRY }}/knowbase-backend:${{ inputs.version }}
            ${{ vars.DOCKER_REGISTRY }}/knowbase-backend:latest

      - uses: docker/build-push-action@v5
        with:
          context: ./frontend
          file: ./frontend/Dockerfile
          push: true
          tags: |
            ${{ vars.DOCKER_REGISTRY }}/knowbase-frontend:${{ inputs.version }}
            ${{ vars.DOCKER_REGISTRY }}/knowbase-frontend:latest

  deploy-prod:
    needs: build-and-push
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://knowbase.internal
    steps:
      - name: Deploy to Production Server
        run: |
          ssh deploy@prod.knowbase.internal "
            cd /opt/knowbase &&
            docker compose -f docker-compose.yml -f docker-compose.prod.yml pull &&
            docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --remove-orphans
          "

      - name: Wait for Health
        run: |
          for i in $(seq 1 30); do
            status=$(curl -s -o /dev/null -w '%{http_code}' https://knowbase.internal/api/v1/health/readiness)
            if [ "$status" = "200" ]; then
              echo "✅ Application healthy after ${i}s"
              exit 0
            fi
            sleep 2
          done
          echo "❌ Application failed to become healthy"
          exit 1

  smoke-test:
    needs: deploy-prod
    runs-on: ubuntu-latest
    steps:
      - name: Quick Smoke Tests
        run: |
          # 1. Health
          curl -f https://knowbase.internal/api/v1/health

          # 2. Auth
          TOKEN=$(curl -s -X POST https://knowbase.internal/api/v1/auth/login \
            -H 'Content-Type: application/json' \
            -d "{\"username\":\"${{ secrets.SMOKE_TEST_USER }}\",\"password\":\"${{ secrets.SMOKE_TEST_PASS }}\"}" \
            | jq -r '.data.access_token')
          [ -n "$TOKEN" ] && echo "✅ Login OK"

          # 3. Query knowledge bases
          curl -sf https://knowbase.internal/api/v1/knowledge-bases \
            -H "Authorization: Bearer $TOKEN" && echo "✅ KB list OK"

          echo "✅ Smoke tests passed"

  create-release:
    needs: smoke-test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      # 生成 Changelog
      - id: changelog
        run: |
          LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
          if [ -n "$LAST_TAG" ]; then
            CHANGES=$(git log ${LAST_TAG}..HEAD --pretty=format:"- %s (%h)" --no-merges)
          else
            CHANGES=$(git log --pretty=format:"- %s (%h)" --no-merges -n 50)
          fi
          echo "changes<<EOF" >> $GITHUB_OUTPUT
          echo "$CHANGES" >> $GITHUB_OUTPUT
          echo "EOF" >> $GITHUB_OUTPUT

      - name: Create Git Tag
        run: |
          git tag -a "v${{ inputs.version }}" -m "Release v${{ inputs.version }}"
          git push origin "v${{ inputs.version }}"

      - name: Create GitHub Release
        uses: softprops/action-gh-release@v1
        with:
          tag_name: v${{ inputs.version }}
          name: Release v${{ inputs.version }}
          body: |
            ## 📦 Release v${{ inputs.version }}

            ### 变更内容
            ${{ steps.changelog.outputs.changes }}

            ### 部署说明
            - Docker Image: `${{ vars.DOCKER_REGISTRY }}/knowbase-backend:${{ inputs.version }}`
            - 部署时间: ${{ github.event.repository.updated_at }}

            ${{ inputs.release_notes }}
          draft: false
          prerelease: false

  notify:
    needs: create-release
    runs-on: ubuntu-latest
    steps:
      - name: Log Release
        run: |
          echo "========================================"
          echo "  🚀 KnowBase v${{ inputs.version }} 已发布到生产环境"
          echo "  部署人: ${{ github.actor }}"
          echo "  时间:   $(date -u +'%Y-%m-%dT%H:%M:%SZ')"
          echo "  状态:   ✅ 成功"
          echo "========================================"
```

### 10.6 版本号规范

采用 **语义化版本 (SemVer)**：`MAJOR.MINOR.PATCH`

| 类型 | 场景 | 示例 |
|------|------|------|
| **MAJOR** | 不兼容的 API 变更、架构重构 | `1.x.x` → `2.0.0` |
| **MINOR** | 向后兼容的功能新增 | `1.2.0` → `1.3.0` |
| **PATCH** | 向后兼容的问题修复 | `1.2.0` → `1.2.1` |
| **Hotfix** | 生产紧急修复，PATCH + 跳过 staging | `1.2.0` → `1.2.1-hotfix` |

**Docker 镜像标签策略：**

| 标签 | 用途 | 示例 |
|------|------|------|
| `latest` | 生产最新稳定版 | `knowbase-backend:latest` |
| `staging-latest` | staging 环境当前版本 | `knowbase-backend:staging-latest` |
| `{version}` | 生产发布版（不可变） | `knowbase-backend:1.2.0` |
| `staging-{date}-{sha}` | staging 快照（不可变） | `knowbase-backend:staging-20260718-abc1234` |

### 10.7 环境晋升流程

```
开发 (dev)             预发布 (staging)            生产 (prod)
──────────            ────────────────           ─────────────
                      
feature branch
    │
    ▼
  PR 流水线
  (lint + unit test
   + build check
   + security scan)
    │
    ▼ (合并到 main)
    │
    ├────────────────→ staging 自动部署
    │                   (integration test
    │                    + E2E test)
    │                        │
    │                   ✅ 测试通过
    │                        │
    │                  手动触发 Release
    │                        │
    ├────────────────────────┼────→ 手动审批 gate
    │                        │         │
    │                        │    deploy to prod
    │                        │    smoke test
    │                        │    create git tag
    │                        │    create GitHub Release
    │                        │    写入发布日志
    │                        │
    ▼                        ▼
  hotfix branch ───────→ 跳过 staging (审批)
  (仅 PATCH 级别修复)    deploy to prod 直接
```

### 10.8 回滚方案

#### 10.8.1 快速回滚（Docker 镜像版本回退）

生产环境通过镜像 tag 回滚，**目标恢复时间 < 3 分钟**：

```bash
# 回滚脚本 scripts/rollback.sh
#!/bin/bash
# 用法: ./scripts/rollback.sh 1.1.9   # 回滚到 v1.1.9

ROLLBACK_VERSION=${1:?请指定回滚版本号, 如: 1.1.9}
REGISTRY=${DOCKER_REGISTRY:-registry.knowbase.internal}

echo "⚠️  即将回滚到 v${ROLLBACK_VERSION}"
echo "当前生产版本: $(docker inspect --format='{{.Config.Image}}' knowbase-backend)"

# 1. 拉取旧版本镜像
docker pull ${REGISTRY}/knowbase-backend:${ROLLBACK_VERSION}
docker pull ${REGISTRY}/knowbase-frontend:${ROLLBACK_VERSION}

# 2. 替换镜像标签
docker tag ${REGISTRY}/knowbase-backend:${ROLLBACK_VERSION} ${REGISTRY}/knowbase-backend:latest
docker tag ${REGISTRY}/knowbase-frontend:${ROLLBACK_VERSION} ${REGISTRY}/knowbase-frontend:latest

# 3. 重启服务
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --remove-orphans

# 4. 等待健康检查
for i in $(seq 1 30); do
  if curl -sf http://localhost:8000/api/v1/health/readiness > /dev/null; then
    echo "✅ 回滚完成，服务已恢复"
    exit 0
  fi
  sleep 2
done
echo "❌ 回滚后服务未能恢复健康状态"
exit 1
```

#### 10.8.2 数据库回滚

```bash
# Alembic 降级到指定版本
docker compose exec backend alembic downgrade <target_revision>

# 例如回退最近一次迁移:
docker compose exec backend alembic downgrade -1
```

#### 10.8.3 回滚安全约束

| 约束 | 说明 |
|------|------|
| **数据兼容** | 所有 migration 必须测试 `upgrade` + `downgrade` 双向可用，CI 中验证 |
| **向量数据** | Milvus 数据不参与回滚（文档向量独立于应用版本） |
| **文件存储** | MinIO 文件不参与回滚（旧版本可正常读取新上传文件） |
| **回滚审计** | 每次回滚必须记录原因、影响范围，写入运维日志 |
| **灰度/金丝雀** | 生产首次部署新版本时，先部署 1 个实例观察 5 分钟，无异常后全量 |

### 10.9 部署检查清单

每次发布前，运维/QA 完成以下检查：

```
发布前检查清单

□ 1. CI  — Staging 流水线全部通过
□ 2. E2E — Playwright E2E 测试通过
□ 3. 安全 — SAST 扫描无高危漏洞
□ 4. 依赖 — safety / npm audit 无 critical 告警
□ 5. Migration — 是否包含数据库迁移？
               □ 是 → 已测试 upgrade + downgrade
               □ 否 → 跳过
□ 6. 配置变更 — 是否新增/修改环境变量？
               □ 是 → .env.prod 已更新，运维已确认
               □ 否 → 跳过
□ 7. 兼容性 — 是否有 API 不兼容变更？
               □ 是 → 前端已适配，灰度发布
               □ 否 → 跳过
□ 8. 容量 — 预估新增资源消耗是否在阈值内？
               □ 是 → 确认通过
               □ 否 → 需提前扩容
□ 9. 回滚方案 — 确认可回滚到的上一个稳定版本
□ 10.通知 — 发布公告已准备（邮件 / 企业 IM）
```

### 10.10 文件变更总结

为支持 CI/CD 及发布流程，以下文件为本章新增：

| 文件 | 说明 |
|------|------|
| `.github/workflows/pr.yml` | PR 流水线：lint → unit test → build check → security scan |
| `.github/workflows/staging.yml` | Staging 流水线：integration test → build & push → deploy → E2E |
| `.github/workflows/release.yml` | 生产发布流水线：trigger → build → approve → deploy → smoke → release |
| `scripts/rollback.sh` | 快速回滚脚本（镜像版本回退 + 健康检查验证） |
| `scripts/deploy-check.sh` | 部署前自动检查清单脚本 |
| `frontend/Dockerfile` | 前端多阶段构建（Vite build → Nginx serve） |
| `docker/backend/entrypoint.sh` | 后端容器启动脚本（等待依赖就绪 → 自动 migration → 启动应用） |

---

## 附录 A：全局配置参数（.env）

```bash
# ========== 应用配置 ==========
APP_NAME=KnowBase
APP_VERSION=1.0.0
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=<generate-random-64-chars>

# ========== 数据库 ==========
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=knowbase
POSTGRES_USER=knowbase
POSTGRES_PASSWORD=<secure-password>

# ========== Redis ==========
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_DB=0

# ========== Milvus ==========
MILVUS_HOST=milvus
MILVUS_PORT=19530
MILVUS_TEXT_COLLECTION=text_chunks
MILVUS_IMAGE_COLLECTION=image_chunks

# ========== MinIO ==========
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=<secure-password>
MINIO_BUCKET=knowbase-documents
MINIO_SECURE=false

# ========== JWT ==========
JWT_SECRET_KEY=<generate-random-64-chars>
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ========== RAG 默认参数 ==========
DEFAULT_TOP_K=5
DEFAULT_SIMILARITY_THRESHOLD=0.65
DEFAULT_VECTOR_WEIGHT=0.7
DEFAULT_KEYWORD_WEIGHT=0.3
RERANKER_TOP_N=3
RETRIEVAL_CACHE_TTL=3600

# ========== 分块默认参数 ==========
CHUNK_SIZE_ZH=800
CHUNK_OVERLAP_ZH=100
CHUNK_SIZE_EN=500
CHUNK_OVERLAP_EN=50
MIN_CHUNK_SIZE_ZH=150
MIN_CHUNK_SIZE_EN=100

# ========== 文档处理 ==========
MAX_FILE_SIZE_TEXT_MB=50
MAX_FILE_SIZE_IMAGE_MB=20
MAX_KB_STORAGE_GB=10
MAX_PLATFORM_STORAGE_GB=500
DOC_PROCESS_TIMEOUT_SECONDS=600
DOC_MAX_RETRY_COUNT=3
RECYCLE_RETENTION_DAYS=30
CONVERSATION_RETENTION_DAYS=180

# ========== 模型健康检查 ==========
MODEL_HEALTH_CHECK_INTERVAL_MINUTES=10
MODEL_HEALTH_FAIL_THRESHOLD=3

# ========== 容量告警阈值 ==========
CAPACITY_ALERT_DISK_WARNING_PERCENT=70
CAPACITY_ALERT_DISK_CRITICAL_PERCENT=85
CAPACITY_ALERT_MEMORY_WARNING_PERCENT=80
CAPACITY_ALERT_MEMORY_CRITICAL_PERCENT=90
CAPACITY_ALERT_MINIO_WARNING_PERCENT=70
CAPACITY_ALERT_MINIO_CRITICAL_PERCENT=85
CAPACITY_ALERT_ERROR_RATE_WARNING=0.01
CAPACITY_ALERT_ERROR_RATE_CRITICAL=0.05
CAPACITY_ALERT_FAILED_DOCS_WARNING=10
CAPACITY_ALERT_FAILED_DOCS_CRITICAL=50
CAPACITY_METRICS_COLLECT_INTERVAL_MINUTES=5

# ========== 对话 ==========
MAX_CONTEXT_ROUNDS=10
MAX_CONCURRENT_REQUESTS_PER_USER=1

# ========== Embedding ==========
EMBEDDING_LOCAL_MODEL=BAAI/bge-m3
EMBEDDING_DEVICE=cpu
EMBEDDING_BATCH_SIZE=32
```
