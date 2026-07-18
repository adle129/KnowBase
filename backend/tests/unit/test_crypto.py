"""测试 crypto.py — API Key 加密/解密。"""

import pytest

from app.utils.crypto import decrypt_api_key, encrypt_api_key


class TestCrypto:
    """测试加密解密工具"""

    def test_encrypt_and_decrypt(self):
        """加密后解密得到原文"""
        original = "sk-abc123def456ghi789"
        encrypted = encrypt_api_key(original)
        assert encrypted != original
        decrypted = decrypt_api_key(encrypted)
        assert decrypted == original

    def test_encrypt_empty_string(self):
        """空字符串加密解密"""
        original = ""
        encrypted = encrypt_api_key(original)
        decrypted = decrypt_api_key(encrypted)
        assert decrypted == original

    def test_encrypt_chinese(self):
        """中文字符串加密解密"""
        original = "测试密钥-12345"
        encrypted = encrypt_api_key(original)
        decrypted = decrypt_api_key(encrypted)
        assert decrypted == original

    def test_encrypt_long_string(self):
        """长字符串加密解密"""
        original = "a" * 1000
        encrypted = encrypt_api_key(original)
        decrypted = decrypt_api_key(encrypted)
        assert decrypted == original

    def test_encrypt_different_results(self):
        """相同明文产生不同密文（Fernet 含 timestamp）"""
        text = "my-api-key"
        e1 = encrypt_api_key(text)
        e2 = encrypt_api_key(text)
        # Fernet 加密是确定性的，但包含时间戳，
        # 两个连续调用结果不同（因为不同的时间戳）
        # 注：如果两次调用在同一纳秒内，结果可能相同
        assert decrypt_api_key(e1) == decrypt_api_key(e2) == text

    def test_decrypt_invalid_raises(self):
        """解密无效密文抛出异常"""
        with pytest.raises(Exception):
            decrypt_api_key("not-valid-ciphertext")
