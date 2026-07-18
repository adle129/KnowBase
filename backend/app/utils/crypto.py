"""
API Key 加密/解密工具。

使用 Fernet 对称加密（AES-128-CBC + HMAC-SHA256），
确保数据库中存储的 API Key 不可明文读取。
"""

import base64

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.config import settings


def _get_fernet() -> Fernet:
    """从配置的加密密钥生成 Fernet 实例。

    如果配置的密钥不是有效的 Fernet key（32字节 base64），
    则通过 PBKDF2 派生。
    """
    key = settings.API_KEY_ENCRYPTION_KEY.encode("utf-8")
    try:
        return Fernet(key)
    except Exception:
        # 不是标准 Fernet key 时，用 PBKDF2 派生
        salt = b"knowbase_fernet_salt_v1"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=480000,
        )
        derived_key = base64.urlsafe_b64encode(kdf.derive(key))
        return Fernet(derived_key)


_fernet = _get_fernet()


def encrypt_api_key(plaintext: str) -> str:
    """加密 API Key。

    Args:
        plaintext: 明文 API Key

    Returns:
        加密后的 base64 字符串
    """
    return _fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_api_key(ciphertext: str) -> str:
    """解密 API Key。

    Args:
        ciphertext: 加密后的 base64 字符串

    Returns:
        明文 API Key

    Raises:
        Exception: 解密失败时抛出
    """
    return _fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
