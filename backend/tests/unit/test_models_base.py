"""测试 ORM 模型 — Base Model 字段和混入类。"""

import time

from app.models.base import (
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    new_uuid,
    utcnow,
)


class TestUUID:
    """测试 UUID 工具函数"""

    def test_new_uuid_is_string(self):
        """new_uuid 返回字符串"""
        uid = new_uuid()
        assert isinstance(uid, str)
        assert len(uid) == 36

    def test_new_uuid_is_unique(self):
        """每次生成的 UUID 不同"""
        uuids = {new_uuid() for _ in range(100)}
        assert len(uuids) == 100


class TestTimestamp:
    """测试时间戳"""

    def test_utcnow_is_utc(self):
        """utcnow 返回 UTC 时间"""
        now = utcnow()
        assert now.tzinfo is not None

    def test_timestamp_mixin_has_fields(self):
        """TimestampMixin 定义 time fields"""
        assert hasattr(TimestampMixin, "created_at")
        assert hasattr(TimestampMixin, "updated_at")


class TestUUIDPrimaryKeyMixin:
    """测试 UUID 主键混入"""

    def test_has_id_field(self):
        """混合类有 id 字段"""
        assert hasattr(UUIDPrimaryKeyMixin, "id")


class TestSoftDeleteMixin:
    """测试软删除混入"""

    def test_has_deleted_at_field(self):
        """混合类有 deleted_at 字段"""
        assert hasattr(SoftDeleteMixin, "deleted_at")

    def test_is_deleted_property(self):
        """is_deleted 属性存在"""
        assert hasattr(SoftDeleteMixin, "is_deleted")
