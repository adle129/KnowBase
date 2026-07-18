"""测试 ORM 模型 — 各模型字段和关系定义。"""

import pytest
from sqlalchemy import inspect
from sqlalchemy.dialects.postgresql import UUID

from app.models.audit_log import AuditLog
from app.models.base import Base
from app.models.capacity_alert import CapacityAlert
from app.models.conversation import Conversation, Message
from app.models.document import Document, DocumentChunk, RecycleBin
from app.models.knowledge_base import (
    KnowledgeBase,
    KbManagePermission,
    KbQueryPermission,
)
from app.models.model_config import ModelConfig, ModelUsageStats
from app.models.user import User, UserGroup, UserGroupMember


# ---------- User 模型 ----------

class TestUserModel:
    """测试 User 模型"""

    def test_tablename(self):
        assert User.__tablename__ == "users"

    def test_columns(self):
        """验证关键字段存在"""
        mapper = inspect(User)
        col_names = {c.key for c in mapper.columns}
        assert "username" in col_names
        assert "password_hash" in col_names
        assert "role" in col_names
        assert "is_active" in col_names
        assert "created_at" in col_names
        assert "updated_at" in col_names

    def test_default_role(self):
        """默认角色为 user"""
        col = inspect(User).columns["role"]
        assert col.default.arg == "user"
        assert col.server_default.arg == "user"

    def test_default_active(self):
        """默认 is_active 为 True"""
        col = inspect(User).columns["is_active"]
        assert col.default.arg is True


class TestUserGroupModel:
    """测试 UserGroup 模型"""

    def test_tablename(self):
        assert UserGroup.__tablename__ == "user_groups"

    def test_columns(self):
        mapper = inspect(UserGroup)
        col_names = {c.key for c in mapper.columns}
        assert "name" in col_names
        assert "description" in col_names
        assert "created_by" in col_names


class TestUserGroupMemberModel:
    """测试 UserGroupMember 模型"""

    def test_tablename(self):
        assert UserGroupMember.__tablename__ == "user_group_members"

    def test_has_unique_constraint(self):
        """user_id + group_id 有唯一约束"""
        table = inspect(UserGroupMember).local_table
        names = {c.name for c in table.constraints}
        assert "uq_user_group_member" in names


# ---------- KnowledgeBase 模型 ----------

class TestKnowledgeBaseModel:
    """测试 KnowledgeBase 模型"""

    def test_tablename(self):
        assert KnowledgeBase.__tablename__ == "knowledge_bases"

    def test_default_visibility(self):
        """默认可见性为 private"""
        col = inspect(KnowledgeBase).columns["visibility"]
        assert col.server_default.arg == "private"


class TestKbQueryPermissionModel:
    """测试 KbQueryPermission 模型"""

    def test_tablename(self):
        assert KbQueryPermission.__tablename__ == "kb_query_permissions"

    def test_columns(self):
        mapper = inspect(KbQueryPermission)
        col_names = {c.key for c in mapper.columns}
        assert "kb_id" in col_names
        assert "target_type" in col_names
        assert "target_id" in col_names
        assert "granted_by" in col_names


class TestKbManagePermissionModel:
    """测试 KbManagePermission 模型"""

    def test_tablename(self):
        assert KbManagePermission.__tablename__ == "kb_manage_permissions"


# ---------- Document 模型 ----------

class TestDocumentModel:
    """测试 Document 模型"""

    def test_tablename(self):
        assert Document.__tablename__ == "documents"

    def test_default_status(self):
        """默认状态为 pending"""
        col = inspect(Document).columns["status"]
        assert col.server_default.arg == "pending"

    def test_has_language_field(self):
        """有语言检测字段"""
        col_names = {c.key for c in inspect(Document).columns}
        assert "language" in col_names


class TestDocumentChunkModel:
    """测试 DocumentChunk 模型"""

    def test_tablename(self):
        assert DocumentChunk.__tablename__ == "document_chunks"

    def test_columns(self):
        col_names = {c.key for c in inspect(DocumentChunk).columns}
        assert "chunk_index" in col_names
        assert "chunk_text" in col_names
        assert "vector_id" in col_names
        assert "language" in col_names


class TestRecycleBinModel:
    """测试 RecycleBin 模型"""

    def test_tablename(self):
        assert RecycleBin.__tablename__ == "recycle_bin"

    def test_columns(self):
        col_names = {c.key for c in inspect(RecycleBin).columns}
        assert "document_id" in col_names
        assert "expires_at" in col_names


# ---------- Conversation 模型 ----------

class TestConversationModel:
    """测试 Conversation 模型"""

    def test_tablename(self):
        assert Conversation.__tablename__ == "conversations"

    def test_default_title(self):
        """默认标题为'新对话'"""
        col = inspect(Conversation).columns["title"]
        assert col.default.arg == "新对话"


class TestMessageModel:
    """测试 Message 模型"""

    def test_tablename(self):
        assert Message.__tablename__ == "messages"

    def test_columns(self):
        col_names = {c.key for c in inspect(Message).columns}
        assert "role" in col_names
        assert "content" in col_names
        assert "sources" in col_names
        assert "feedback" in col_names


# ---------- ModelConfig 模型 ----------

class TestModelConfigModel:
    """测试 ModelConfig 模型"""

    def test_tablename(self):
        assert ModelConfig.__tablename__ == "model_configs"

    def test_default_health_status(self):
        """默认健康状态为 unknown"""
        col = inspect(ModelConfig).columns["health_status"]
        assert col.server_default.arg == "unknown"

    def test_columns(self):
        col_names = {c.key for c in inspect(ModelConfig).columns}
        assert "category" in col_names
        assert "provider" in col_names
        assert "api_key_enc" in col_names
        assert "supported_langs" in col_names
        assert "is_default" in col_names
        assert "is_enabled" in col_names


class TestModelUsageStatsModel:
    """测试 ModelUsageStats 模型"""

    def test_tablename(self):
        assert ModelUsageStats.__tablename__ == "model_usage_stats"

    def test_has_unique_constraint(self):
        """model_id + date 唯一"""
        table = inspect(ModelUsageStats).local_table
        constraint_names = {c.name for c in table.constraints}
        uq_constraints = [n for n in constraint_names if n and n.startswith("uq_")]
        assert len(uq_constraints) > 0


# ---------- AuditLog 模型 ----------

class TestAuditLogModel:
    """测试 AuditLog 模型"""

    def test_tablename(self):
        assert AuditLog.__tablename__ == "audit_logs"

    def test_columns(self):
        col_names = {c.key for c in inspect(AuditLog).columns}
        assert "action" in col_names
        assert "operator_id" in col_names
        assert "operator_ip" in col_names
        assert "target_type" in col_names
        assert "detail" in col_names


# ---------- CapacityAlert 模型 ----------

class TestCapacityAlertModel:
    """测试 CapacityAlert 模型"""

    def test_tablename(self):
        assert CapacityAlert.__tablename__ == "capacity_alerts"

    def test_columns(self):
        col_names = {c.key for c in inspect(CapacityAlert).columns}
        assert "alert_type" in col_names
        assert "level" in col_names
        assert "current_value" in col_names
        assert "acknowledged" in col_names


# ---------- 完整性检查 ----------

class TestModelRegistry:
    """测试所有模型均已注册到 Base.metadata"""

    def test_all_models_registered(self):
        """Base.metadata 包含全部 12 个模型"""
        tables = Base.metadata.tables
        table_names = set(tables.keys())
        expected = {
            "users", "user_groups", "user_group_members",
            "knowledge_bases", "kb_query_permissions", "kb_manage_permissions",
            "documents", "document_chunks", "recycle_bin",
            "conversations", "messages",
            "model_configs", "model_usage_stats",
            "audit_logs", "capacity_alerts",
        }
        missing = expected - table_names
        assert not missing, f"未注册的表: {missing}"
