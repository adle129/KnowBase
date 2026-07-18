# 开发计划：模块开发顺序与任务列表

> 关联文档：[REQUIREMENTS.md](../REQUIREMENTS.md) | [architecture.md](architecture.md)

---

## 开发阶段总览

```
阶段一：基础         阶段二：平台核心      阶段三：业务核心
 ┌──① 项目脚手架    ┌──③ 用户认证模块    ┌──⑤ 知识库管理模块
 │  └──② 数据模型层  │  └──④ 模型管理模块  │  └──⑥ 文档处理模块
 │                   │                    │  └──⑦ RAG向量化与检索
 │                   │                    │
 └─ 约 2-3 天 ────── └─ 约 3-4 天 ─────── └─ 约 5-7 天 ──────

阶段四：用户交互     阶段五：运维与管理    阶段六：交付
 ┌──⑧ 对话模块      ┌──⑨ 管理员功能模块  ┌──⑪ 前端界面
 │                   │  └──⑩ 健康与监控   │  └──⑫ Docker Compose 整合
 │                   │                    │  └──⑬ 集成测试与 CI 验证
 │                   │                    │  └──⑭ 备份迁移与文档
 │                   │                    │
 └─ 约 3-4 天 ────── └─ 约 2-3 天 ─────── └─ 约 5-7 天 ──────
```

---

## ① 项目脚手架和基础设施

**目标**：创建项目骨架，确保所有基础组件可用，为后续模块开发提供统一底座。

| # | 任务 | 产出文件 |
|---|------|---------|
| 1.1 | 创建项目目录结构（backend/frontend/scripts/data/docs/docker） | 完整目录树 |
| 1.2 | 编写 `pyproject.toml`，定义依赖（FastAPI/SQLAlchemy/Celery/...）和 `[dev]` 可选依赖 | `backend/pyproject.toml` |
| 1.3 | 编写 `config.py`，读取 `.env` 所有环境变量，生成 Settings 单例 | `backend/app/config.py` |
| 1.4 | 编写 `main.py`—FastAPI 应用入口：启动事件（DB 连接池初始化、Redis 连接）、关闭事件（资源释放） | `backend/app/main.py` |
| 1.5 | 编写全局异常处理器，统一错误码和响应格式 | `backend/app/exceptions.py` |
| 1.6 | 编写 CORS 中间件 + 速率限制中间件框架 | `backend/app/middleware/cors.py`, `rate_limit.py` |
| 1.7 | 编写 `structlog` 结构化日志配置，支持 JSON 输出，日志级别可配置 | `backend/app/utils/logging.py` |
| 1.8 | 编写 Celery 实例化模块（Redis broker） | `backend/app/tasks/celery_app.py` |
| 1.9 | 编写 `/health` Liveness 端点，返回 `{"status":"ok"}` | `backend/app/api/v1/health.py` |
| 1.10 | 编写 Backend Dockerfile（多阶段构建 dev/prod）+ entrypoint.sh（等待依赖→迁移→启动） | `docker/backend/Dockerfile`, `entrypoint.sh` |
| 1.11 | 编写 `.env` 和 `.env.example` 模板 | `.env`, `.env.example` |

---

## ② 数据库模型层

**目标**：建立完整的数据库 Schema，包含所有表的 ORM 模型和初始迁移。

| # | 任务 | 产出文件 |
|---|------|---------|
| 2.1 | 编写 Base Model（UUID PK、created_at、updated_at、软删除 mixin） | `backend/app/models/base.py` |
| 2.2 | 编写 User / UserGroup / UserGroupMember 模型 | `backend/app/models/user.py`, `user_group.py` |
| 2.3 | 编写 KnowledgeBase / KbQueryPermission / KbManagePermission 模型 | `backend/app/models/knowledge_base.py` |
| 2.4 | 编写 Document / DocumentChunk / RecycleBin 模型 | `backend/app/models/document.py`, `recycle_bin.py` |
| 2.5 | 编写 Conversation / Message 模型 | `backend/app/models/conversation.py`, `message.py` |
| 2.6 | 编写 ModelConfig / ModelUsageStats 模型 | `backend/app/models/model_config.py` |
| 2.7 | 编写 AuditLog 模型 | `backend/app/models/audit_log.py` |
| 2.8 | 编写 CapacityAlert 模型 | `backend/app/models/capacity_alert.py` |
| 2.9 | 初始化 Alembic + 生成初始迁移脚本 | `backend/alembic/`, `alembic.ini` |
| 2.10 | 编写审计日志中间件（自动记录请求 action/operator_ip/target），按需在各模块中显式调用 | `backend/app/middleware/audit.py` |
| 2.11 | 编写 `dependencies.py` — FastAPI 依赖注入（get_db session、get_current_user） | `backend/app/dependencies.py` |

---

## ③ 用户认证模块

**目标**：实现完整的用户管理和 JWT 认证体系。

| # | 任务 | 产出文件 |
|---|------|---------|
| 3.1 | 编写 `crypto.py` — Fernet 对称加密工具（用于 API Key 加密存储） | `backend/app/utils/crypto.py` |
| 3.2 | 编写 `auth_service.py` — JWT 签发/验证/刷新、bcrypt 密码哈希、Token 黑名单（Redis） | `backend/app/services/auth_service.py` |
| 3.3 | 编写 Auth API — `/auth/login`、`/auth/refresh`、`/auth/logout`、`/auth/me` | `backend/app/api/v1/auth.py` |
| 3.4 | 编写 JWT 认证中间件 — 解析 Bearer Token，注入 request.current_user | `backend/app/middleware/auth.py` |
| 3.5 | 编写 RBAC 角色校验依赖 — `require_role("super_admin")`、`require_role("kb_admin")` | `backend/app/dependencies.py` |
| 3.6 | 编写 User CRUD API — 创建/列表/详情/更新/删除/重置密码（Admin 权限） | `backend/app/api/v1/users.py` |
| 3.7 | 编写 `user_service.py` — 用户 CRUD 业务逻辑 | `backend/app/services/user_service.py` |
| 3.8 | 编写 User/Login/Token 等 Pydantic Schema | `backend/app/schemas/auth.py`, `user.py` |
| 3.9 | 编写 Unit Tests — JWT 签发/过期/刷新、密码哈希、用户 CRUD | `backend/tests/unit/test_auth.py`, `test_users.py` |
| 3.10 | 编写 API Tests — 登录流程、权限校验、Token 刷新 | `backend/tests/api/test_auth.py`, `test_users.py` |
| 3.11 | 审计日志埋点 — 用户登录、创建、删除、密码重置操作 | 随上述 service 同步编写 |

---

## ④ 模型管理模块

**目标**：实现 4 类模型的配置管理、连通性测试、健康检查和自动切换。

| # | 任务 | 产出文件 |
|---|------|---------|
| 4.1 | 编写 `model_service.py` — ModelConfig CRUD、默认模型设置（同类别互斥）、健康检查逻辑、自动切换 | `backend/app/services/model_service.py` |
| 4.2 | 编写 `llm_adapter.py` — 统一 LLM 调用接口（支持 OpenAI/Ollama/vLLM 三种 Provider） | `backend/app/connectors/llm_adapter.py` |
| 4.3 | 编写 `embedding_adapter.py` — 统一 Embedding 调用接口（本地 BGE-M3 + API 模式） | `backend/app/connectors/embedding_adapter.py` |
| 4.4 | 编写 `reranker_adapter.py` — 统一 Reranker 调用接口 | `backend/app/connectors/reranker_adapter.py` |
| 4.5 | 编写 Model API — CRUD/连通性测试/设为默认/使用统计 | `backend/app/api/v1/models.py` |
| 4.6 | 编写 Celery 定时任务 — 模型健康检查（每 10 分钟，4 类模型分别检测） | `backend/app/tasks/health_check_tasks.py` |
| 4.7 | 模型健康异常 → 自动切换默认模型 + 记录告警 | 含在 health_check_tasks.py |
| 4.8 | 编写 Model Pydantic Schema（含 supported_langs 字段） | `backend/app/schemas/model_config.py` |
| 4.9 | 编写 Unit Tests — API Key 加解密、模型连通性检测 mock、自动切换逻辑 | `backend/tests/unit/test_model_service.py` |
| 4.10 | 编写 API Tests — 模型 CRUD、连通性测试、默认模型切换 | `backend/tests/api/test_models.py` |
| 4.11 | 审计日志埋点 — 模型添加/删除/配置变更、手动切换默认模型 | 随 service 同步编写 |

---

## ⑤ 知识库管理模块

**目标**：实现知识库 CRUD、权限体系、用户组管理。

| # | 任务 | 产出文件 |
|---|------|---------|
| 5.1 | 编写 `kb_service.py` — KB CRUD、存储限额校验、文档计数 | `backend/app/services/knowledge_base_service.py` |
| 5.2 | 编写 KB Permissions 业务逻辑 — 查询权限/管理权限独立授予/撤销，权限并集计算（个人 ∪ 所属组） | `backend/app/services/knowledge_base_service.py` |
| 5.3 | 编写 Knowledge Base API — CRUD/权限查看/权限授予/权限撤销 | `backend/app/api/v1/knowledge_bases.py` |
| 5.4 | 编写 User Group API — CRUD/添加成员/移除成员 | `backend/app/api/v1/groups.py` |
| 5.5 | 编写 KB 选择器接口 — 返回当前用户有权访问的知识库列表（前端对话页使用） | `backend/app/api/v1/knowledge_bases.py` |
| 5.6 | 编写 KB/Group/Permission Pydantic Schema | `backend/app/schemas/knowledge_base.py`, `group.py` |
| 5.7 | 编写 Unit Tests — 权限计算（单人/多组取并集/公开KB全覆盖） | `backend/tests/unit/test_permission.py` |
| 5.8 | 编写 API Tests — KB CRUD、权限授予/撤销/校验、用户组批量授权 | `backend/tests/api/test_knowledge_bases.py`, `test_groups.py` |
| 5.9 | 审计日志埋点 — KB 创建/删除/更新、权限授予/撤销、用户组变更 | 随 service 同步编写 |

---

## ⑥ 文档处理模块

**目标**：实现文件上传、格式解析、OCR、异步处理状态机、回收站。

| # | 任务 | 产出文件 |
|---|------|---------|
| 6.1 | 编写 `storage.py` — MinIO 操作封装（上传/下载/删除/预签名 URL） | `backend/app/connectors/storage.py` |
| 6.2 | 编写 `file_parser.py` — 多格式解析器（PyMuPDF for PDF, python-docx, openpyxl, python-pptx, TXT） | `backend/app/utils/file_parser.py` |
| 6.3 | 编写 `ocr_service.py` — PaddleOCR 识别（扫描版 PDF 逐页转图片→OCR、单图片 OCR） | `backend/app/services/ocr_service.py` |
| 6.4 | 编写 `document_service.py` — 文档 CRUD、状态机（pending→processing→ready/failed）、上传校验（大小/类型/单KB上限/平台总上限）、SHA-256 去重 + 同名覆盖确认、重新处理触发 | `backend/app/services/document_service.py` |
| 6.5 | 编写 `file_service.py` — 文件解析流程编排（检测类型→解析器→OCR 如需要→MinIO 存储） | `backend/app/services/file_service.py` |
| 6.6 | 编写 Document API — 上传/列表/详情/删除/重新处理/下载原文 | `backend/app/api/v1/documents.py` |
| 6.7 | 编写 Recycle Bin API — 列表/恢复/永久删除 | `backend/app/api/v1/documents.py` |
| 6.8 | 编写 Celery 文档处理任务 — 异步处理链：解析→OCR→分块→Embedding→写入向量库，指数退避重试 3 次，超时 10min | `backend/app/tasks/document_tasks.py` |
| 6.9 | 编写 MinIO 客户端初始化 + Bucket 自动创建 | 含在 6.1 |
| 6.10 | 编写 Document Pydantic Schema | `backend/app/schemas/document.py` |
| 6.11 | 编写 Unit Tests — 各格式解析器、OCR、MinIO mock、状态机 | `backend/tests/unit/test_file_parser.py`, `test_ocr.py`, `test_document.py` |
| 6.12 | 编写 API Tests — 上传/下载/删除/恢复/永久删除 | `backend/tests/api/test_documents.py` |
| 6.13 | 审计日志埋点 — 文档上传/删除/覆盖/恢复 | 随 service 同步编写 |

---

## ⑦ RAG 向量化与检索模块

**目标**：实现语言感知分块、向量化、Milvus 索引、混合检索 + RRF 融合 + Reranker 重排序。

| # | 任务 | 产出文件 |
|---|------|---------|
| 7.1 | 编写 `language_service.py` — fasttext 文档语言检测、langdetect query 语言检测 | `backend/app/services/language_service.py` |
| 7.2 | 编写 `text_splitter.py` — 语言感知分块器（中/英/混合三套策略，全局默认参数 + KB 级覆盖） | `backend/app/utils/text_splitter.py` |
| 7.3 | 编写 `chunking_service.py` — 分块编排：语言检测→选择分块策略→执行分块→标注 language 字段 | `backend/app/services/chunking_service.py` |
| 7.4 | 编写 `embedding_service.py` — 批量向量化（BGE-M3 本地优先 + API fallback，batch_size 可配置） | `backend/app/services/embedding_service.py` |
| 7.5 | 编写 `vector_store.py` — Milvus 操作封装（创建 Collection、HNSW 索引、jieba analyzer 配置、批量插入、按 kb_id 删除、标量过滤搜索） | `backend/app/connectors/vector_store.py` |
| 7.6 | 编写 `retrieval_service.py` — 混合检索：向量检索 + BM25 关键词检索 → RRF 融合 → 结果去重 → 相似度阈值过滤 → 可选 BGE-Reranker 重排序 → 返回 top_k 结果 | `backend/app/services/retrieval_service.py` |
| 7.7 | 编写 Redis 检索缓存逻辑 — TTL 1h，文档更新/删除时主动失效 | 含在 7.6 |
| 7.8 | Integration Tests — 文档处理→向量写入→混合检索→Reranker 全链路 | `backend/tests/integration/test_rag_flow.py` |

---

## ⑧ 对话模块

**目标**：实现 SSE 流式对话、历史对话管理、来源引用、反馈。

| # | 任务 | 产出文件 |
|---|------|---------|
| 8.1 | 编写 `conversation_service.py` — 对话 CRUD、消息存储、上下文窗口管理（10 轮/Token 超限截断）、重命名/删除/搜索 | `backend/app/services/conversation_service.py` |
| 8.2 | 编写 `rag_service.py` — RAG 核心编排：query 语言检测→检索→Rerank→Prompt 模板选择→构建 messages→LLM 流式调用→来源附注 | `backend/app/services/rag_service.py` |
| 8.3 | 编写 Conversation API — 列表/新建/详情/更新/删除/导出（Markdown/PDF） | `backend/app/api/v1/conversations.py` |
| 8.4 | 编写 Message API — 发送消息（SSE 流式端点）、点赞/踩反馈 | `backend/app/api/v1/messages.py` |
| 8.5 | 实现 SSE 流式协议 — token/sources/done/error 事件 | 含在 8.4 |
| 8.6 | 实现异常处理 — 模型超时重试提示、检索无结果告知用户（Prompt 模板内）、流式中断保留已有内容+重试、同一用户并发请求限制 | 含在 8.2、8.4 |
| 8.7 | 实现「停止生成」逻辑 — 前端中断 SSE 连接 → 后端检测连接断开 → 停止 LLM 流式读取 | `backend/app/api/v1/messages.py` |
| 8.8 | 实现模型切换 + 知识库选择逻辑（不选则为纯模型对话） | 含在 8.2 |
| 8.9 | 实现对话记录持久化 + 默认保留 180 天自动清理（Celery 定时任务） | `backend/app/tasks/cleanup_tasks.py` |
| 8.10 | 编写 Conversation/Message Pydantic Schema | `backend/app/schemas/conversation.py`, `message.py` |
| 8.11 | 编写 Unit Tests — 上下文窗口管理、Token 超限截断、检索无结果 Prompt | `backend/tests/unit/test_rag.py` |
| 8.12 | 编写 API Tests — SSE 流式响应解析、对话 CRUD | `backend/tests/api/test_conversations.py` |
| 8.13 | 审计日志埋点 — 对话创建/删除 | 随 service 同步编写 |

---

## ⑨ 管理员功能模块

**目标**：实现管理看板和数据统计。

| # | 任务 | 产出文件 |
|---|------|---------|
| 9.1 | 编写 `dashboard_service.py` — 数据概览聚合查询、7 天提问趋势、KB 文档占比、问答质量报告、高频词云数据 | `backend/app/services/dashboard_service.py` |
| 9.2 | 编写 Dashboard API — overview/qa-trends/kb-distribution/qa-quality/hot-questions/model-usage | `backend/app/api/v1/dashboard.py` |
| 9.3 | 编写 Audit Log API — 分页列表 + 筛选（按操作人/操作类型/时间范围）+ 导出 | `backend/app/api/v1/audits.py` |
| 9.4 | 编写 Dashboard Pydantic Schema | `backend/app/schemas/dashboard.py` |
| 9.5 | 编写 API Tests — 看板数据准确性、审计日志筛选 | `backend/tests/api/test_dashboard.py`, `test_audits.py` |

---

## ⑩ 健康检查与运维监控

**目标**：实现三级健康检查、容量告警、Docker 化监控。

| # | 任务 | 产出文件 |
|---|------|---------|
| 10.1 | 编写 `health_service.py` — 完整实现：Liveness（进程度活）、Readiness（DB/Redis/Milvus/MinIO/Celery/Disk 逐项检测）、Metrics（系统资源/存储/应用/模型/连接池指标采集） | `backend/app/services/health_service.py` |
| 10.2 | 编写 `/health/readiness` 端点 — 返回全部依赖健康状态 JSON | `backend/app/api/v1/health.py` |
| 10.3 | 编写 `/health/metrics` 端点 — 返回容量监控指标，需认证 | `backend/app/api/v1/health.py` |
| 10.4 | 编写 `/health/alerts` 端点 — 告警列表（分页+筛选）+ 确认接口 | `backend/app/api/v1/health.py` |
| 10.5 | 编写 `metrics_collector.py` — Celery 定时任务：每 5 分钟采集容量指标、与阈值对比、触发告警写入 capacity_alerts 表 | `backend/app/tasks/metrics_collector.py` |
| 10.6 | 编写 requests metrics 中间件 — 请求计数 + 延迟统计写入 Redis（用于 `/health/metrics` 聚合） | `backend/app/middleware/metrics.py` |
| 10.7 | 编写 Health Schema | `backend/app/schemas/health.py` |

---

## ⑪ 前端界面

**目标**：实现完整的 React SPA，包含对话界面和管理后台。

| # | 任务 | 产出文件 |
|---|------|---------|
| 11.1 | 初始化 Vite + React 18 + TypeScript 项目，安装 Ant Design 5 / Zustand / react-router 等依赖 | `frontend/package.json`, `vite.config.ts` |
| 11.2 | 编写 API client 封装 — Axios 实例、请求/响应拦截器、401 自动刷新 Token、SSE 消费工具函数 | `frontend/src/api/client.ts` |
| 11.3 | 编写 Auth 相关 — 登录页、注册页、Zustand authStore（Token 管理、用户信息）、路由守卫 | `frontend/src/pages/auth/`, `stores/authStore.ts` |
| 11.4 | 编写布局组件 — 管理员侧边栏 + Header + 面包屑；普通用户顶部导航 | `frontend/src/components/layout/` |
| 11.5 | 编写三栏对话页 — 左侧历史对话列表（按时间分组、重命名/删除/搜索）、中间对话主区域、右侧可折叠来源面板 | `frontend/src/pages/chat/ChatPage.tsx` |
| 11.6 | 编写 Chat 组件 — MessageBubble（Markdown 渲染、代码块复制、LaTeX 公式）、SSE 流式接收（fetch ReadableStream）、停止生成按钮、模型选择器、KB 多选选择器 | `frontend/src/components/chat/` |
| 11.7 | 编写 Chat Store — 消息列表、流式内容累积、加载状态、模型/KB 选择状态 | `frontend/src/stores/chatStore.ts` |
| 11.8 | 编写历史对话面板 — 搜索、时间分组、重命名（内联编辑）、删除确认 | `frontend/src/pages/chat/HistoryPanel.tsx` |
| 11.9 | 编写点赞/踩/重新生成/复制全文/导出 功能 | 含在 Chat 组件中 |
| 11.10 | 编写来源面板 — 来源文档名、KB 名、相关段落、相似度得分、点击预览/下载原文 | `frontend/src/components/chat/SourcePanel.tsx` |
| 11.11 | 编写管理后台页面 — Dashboard / 用户管理 / KB 管理 / 文档管理 / 模型管理 / 审计日志 | `frontend/src/pages/admin/` |
| 11.12 | 编写模型管理页面 — 4 类别 Tab、添加/编辑弹窗（含 API Key 加密输入）、连通性测试按钮、默认模型标记、健康状态标签 | `frontend/src/pages/admin/ModelManagement.tsx` |
| 11.13 | 编写文档管理页面 — 文档列表（状态标签/进度条）、多文件上传（拖拽 + 进度）、回收站、重新处理按钮 | `frontend/src/pages/admin/DocumentManagement.tsx` |
| 11.14 | 编写用户管理页面 — 用户列表、角色下拉、创建/编辑弹窗、用户组标签 | `frontend/src/pages/admin/UserManagement.tsx` |
| 11.15 | 编写 KB 管理页面 — 权限矩阵（用户/组 × 查询/管理）、存储限额进度条 | `frontend/src/pages/admin/KnowledgeBaseManagement.tsx` |
| 11.16 | 编写看板页面 — 统计卡片、ECharts/Recharts 趋势图、词云、模型使用汇总表 | `frontend/src/pages/admin/Dashboard.tsx` |
| 11.17 | 编写审计日志页面 — 时间线列表、多条件筛选、导出按钮 | `frontend/src/pages/admin/AuditLogs.tsx` |
| 11.18 | 编写告警 Banner — 管理页面顶部告警提示条（绿/橙/红三色） | `frontend/src/components/common/AlertBanner.tsx` |
| 11.19 | 编写暗色/亮色主题切换（Ant Design ConfigProvider `theme`） | `frontend/src/App.tsx` |
| 11.20 | 前端测试 — 关键组件 Unit Test（vitest）、E2E Playwright（登录→对话→查看来源 全流程） | `frontend/tests/` |

---

## ⑫ Docker Compose 整合

**目标**：实现一键 `docker compose up -d` 启动全套环境。

| # | 任务 | 产出文件 |
|---|------|---------|
| 12.1 | 编写 `docker-compose.yml` — 公共编排定义（所有服务 + 网络 + 卷 + 公共变量） | `docker-compose.yml` |
| 12.2 | 编写 `docker-compose.dev.yml` — 开发环境覆盖（端口暴露、源码挂载、Vite dev server、debugpy） | `docker-compose.dev.yml` |
| 12.3 | 编写 `docker-compose.prod.yml` — 生产环境覆盖（无端口暴露、资源限制、日志轮转、SSL） | `docker-compose.prod.yml` |
| 12.4 | 编写 `nginx.dev.conf` — 开发环境：代理到 Vite :3000 + Backend :8000 | `docker/nginx/nginx.dev.conf` |
| 12.5 | 编写 `nginx.prod.conf` — 生产环境：serve 前端静态文件 + 代理 Backend + SSL 终结 + SSE 长连接超时 + health 端点 IP 白名单 | `docker/nginx/nginx.prod.conf` |
| 12.6 | 编写 Celery Dockerfile — 复用 Backend 镜像，不同 CMD | `docker/celery/Dockerfile` |
| 12.7 | 编写 Frontend Dockerfile — 多阶段：node build → nginx serve | `frontend/Dockerfile` |
| 12.8 | 编写 Makefile — dev/prod/staging/test/backup/migrate/health/scale 命令 | `Makefile` |
| 12.9 | 编写 `download_models.py` — 启动时自动下载 BGE-M3 / BGE-Reranker / PaddleOCR 模型到共享卷 | `scripts/download_models.py` |
| 12.10 | 验证 — `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d` 一键启动，所有服务 healthy | — |
| 12.11 | 验证 — `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d` 一键启动，所有服务 healthy | — |

---

## ⑬ 集成测试与 CI 验证

**目标**：所有模块的集成测试 + GitHub Actions 流水线。

| # | 任务 | 产出文件 |
|---|------|---------|
| 13.1 | 编写文档处理全流程集成测试 — 上传各格式文件→解析→分块→向量化→检索验证 | `backend/tests/integration/test_document_flow.py` |
| 13.2 | 编写对话问答全流程集成测试 — 创建对话→发送消息→SSE 流式响应解析→来源引用验证→反馈 | `backend/tests/integration/test_qa_flow.py` |
| 13.3 | 编写权限变更全流程集成测试 — 授予→校验→撤销→校验（含用户组并集） | `backend/tests/integration/test_permission_flow.py` |
| 13.4 | 编写模型管理集成测试 — 添加→连通性测试→设为默认→健康检查→故障切换 | `backend/tests/integration/test_model_flow.py` |
| 13.5 | 编写 E2E Playwright 测试 — 登录→新建对话→选择KB→发送消息→查看来源→点赞 | `frontend/tests/integration/chat-e2e.spec.ts` |
| 13.6 | 编写 `run_tests.sh` — 一键运行所有测试：backend unit + api + integration + frontend unit + e2e，输出汇总报告 | `scripts/run_tests.sh` |
| 13.7 | 编写 `.github/workflows/pr.yml` — PR 流水线：lint + type check + unit test + build check + security scan | `.github/workflows/pr.yml` |
| 13.8 | 编写 `.github/workflows/staging.yml` — Staging 流水线：integration test → build & push → deploy → E2E | `.github/workflows/staging.yml` |
| 13.9 | 编写 `.github/workflows/release.yml` — 生产发布流水线：手动触发 → build & push → 审批 → deploy → smoke test → tag → release | `.github/workflows/release.yml` |

---

## ⑭ 备份迁移与文档

**目标**：可交付的完整项目文档和运维脚本。

| # | 任务 | 产出文件 |
|---|------|---------|
| 14.1 | 编写 `README.md` — 项目简介、功能特性、技术栈、快速开始、配置指南、架构图 | `README.md` |
| 14.2 | 编写 `deployment.md` — 部署文档（环境要求、安装步骤、SSL 配置、备份恢复、扩容指南） | `docs/deployment.md` |
| 14.3 | 编写 `development.md` — 开发指南（项目结构、本地开发环境搭建、编码规范、测试指南、Git 工作流） | `docs/development.md` |
| 14.4 | 编写 `backup.sh` — 数据备份脚本（全量 tar.gz + 可选增量 rsync，支持定时 cron） | `scripts/backup.sh` |
| 14.5 | 编写 `migrate.sh` — 数据迁移脚本（导出→传输→导入→验证） | `scripts/migrate.sh` |
| 14.6 | 编写 `rollback.sh` — 快速回滚脚本（镜像版本回退 + 健康验证） | `scripts/rollback.sh` |
| 14.7 | 编写 `seed_data.py` — 初始化种子数据（默认超级管理员、内置 Prompt 模板、示例模型配置） | `scripts/seed_data.py` |
| 14.8 | 编写 `deploy-check.sh` — 部署前自动检查清单脚本 | `scripts/deploy-check.sh` |

---

## 模块依赖关系

```
① 项目脚手架 ───── 所有模块的前置依赖
    │
② 数据模型层 ───── ③④⑤⑥⑦⑧⑨⑩ 的前置依赖
    │
    ├──③ 用户认证 ───── ④⑤⑥⑦⑧⑨⑪ 的前置依赖（需登录）
    │
    ├──④ 模型管理 ───── ⑥⑦⑧ 的前置依赖（需 LLM/Embedding/Reranker）
    │
    ├──⑤ 知识库管理 ─── ⑥⑧ 的前置依赖（文档归属KB、对话选择KB）
    │
    ├──⑥ 文档处理 ───── ⑦ 的前置依赖（⑦的输入是⑥产出的文本块）
    │       │
    │       └──⑦ RAG向量化与检索 ─── ⑧ 的前置依赖（对话需检索）
    │
    ├──⑧ 对话模块 ───── ⑨⑪ 的前置依赖（统计需要对话数据）
    │
    ├──⑨ 管理员功能 ─── 独立（聚合查询②~⑧的数据）
    │
    └──⑩ 健康与监控 ─── 独立（检测所有服务和依赖）
    
⑪ 前端界面 ───── ③④⑤⑥⑧⑨ 的前端实现（需后端 API 就绪）
⑫ Docker Compose ─ ①②③④⑤⑥⑦⑧⑨⑩ 全部完成后整合
⑬ 集成测试 ─────── ③~⑧ 全部完成后编写
⑭ 备份与文档 ───── 全模块完成后编写
```

---

## 开发约定

1. **每完成一个模块**，运行该模块的 unit test + API test，确保编译和测试均通过
2. **代码注释**：所有 public 函数/类/方法，使用 docstring 注释（中文）。关键逻辑添加行内注释
3. **审计日志**：各模块开发时同步埋点，不集中后补
4. **API 文档**：FastAPI 自动生成 `/docs`，Schema 中的 `description` 和 `example` 必须填写
5. **提交规范**：`{type}({module}): {description}`，如 `feat(auth): 实现JWT登录接口`，末尾带 `Co-Authored-By: Claude <noreply@anthropic.com>`
