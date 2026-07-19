"""MinIO 对象存储操作封装 — 懒加载。"""

import io

from app.config import settings


class StorageClient:
    """MinIO 客户端封装 — 首次使用时连接。"""

    def __init__(self):
        self._client = None

    @property
    def client(self):
        """懒加载 MinIO 客户端。"""
        if self._client is None:
            from minio import Minio
            self._client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE,
            )
            if not self._client.bucket_exists(settings.MINIO_BUCKET):
                self._client.make_bucket(settings.MINIO_BUCKET)
        return self._client

    async def upload(self, object_key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self.client.put_object(
                settings.MINIO_BUCKET, object_key, io.BytesIO(data), len(data), content_type
            ),
        )
        return object_key

    async def download(self, object_key: str) -> bytes:
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None, lambda: self.client.get_object(settings.MINIO_BUCKET, object_key)
        )
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    async def delete(self, object_key: str) -> None:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None, lambda: self.client.remove_object(settings.MINIO_BUCKET, object_key)
        )


storage_client = StorageClient()
