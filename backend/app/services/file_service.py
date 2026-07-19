"""
文件处理服务 — 编排文件解析、OCR、存储流程。
"""

import hashlib
import os
import tempfile
from pathlib import Path

from app.config import settings
from app.connectors.storage import storage_client
from app.utils.file_parser import FileParser


async def process_file_content(
    file_data: bytes, filename: str, file_type: str,
) -> tuple[str, str]:
    """处理上传文件的完整流程。

    Args:
        file_data: 原始文件字节
        filename: 原始文件名
        file_type: 文件类型

    Returns:
        (storage_path, extracted_text) — MinIO 路径和解析后的文本
    """
    # 1. 计算 SHA-256
    file_hash = hashlib.sha256(file_data).hexdigest()

    # 2. 上传到 MinIO
    object_key = f"documents/{file_hash}/{filename}"
    await storage_client.upload(object_key, file_data)

    # 3. 写入临时文件用于解析
    with tempfile.NamedTemporaryFile(suffix=f".{file_type}", delete=False) as tmp:
        tmp.write(file_data)
        tmp_path = tmp.name

    try:
        # 4. 解析文本
        text = await FileParser.parse(tmp_path, file_type)
    finally:
        os.unlink(tmp_path)

    return object_key, text


def validate_file(filename: str, file_size: int) -> str | None:
    """校验文件大小和类型。

    Args:
        filename: 文件名
        file_size: 文件大小（字节）

    Returns:
        校验失败时返回错误消息，成功返回 None
    """
    ext = Path(filename).suffix.lower().lstrip(".")
    supported = {"pdf", "docx", "xlsx", "pptx", "txt", "png", "jpg", "jpeg"}

    if ext not in supported:
        return f"不支持的文件类型: {ext}，支持: {', '.join(sorted(supported))}"

    is_image = ext in ("png", "jpg", "jpeg")
    max_size = settings.MAX_FILE_SIZE_IMAGE_MB if is_image else settings.MAX_FILE_SIZE_TEXT_MB
    max_bytes = max_size * 1024 * 1024

    if file_size > max_bytes:
        return f"文件大小 {file_size / 1024 / 1024:.1f}MB 超过限制 {max_size}MB"

    if file_size == 0:
        return "不能上传空文件"

    return None
