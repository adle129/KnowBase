"""
Milvus 向量库操作封装。

提供 Collection 创建、向量增删查、BM25 全文索引等功能。
"""

from app.config import settings


class VectorStore:
    """Milvus 向量库封装。

    管理 text_chunks 和 image_chunks 两个 Collection。
    """

    def __init__(self):
        self._client = None
        self._init_done = False

    async def _ensure_init(self):
        """懒初始化 Milvus 连接。"""
        if self._init_done:
            return
        try:
            from pymilvus import connections
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT,
            )
            self._init_done = True
        except Exception:
            # Milvus 不可用时降级
            self._init_done = True

    async def create_collections(self):
        """创建 text_chunks 和 image_chunks Collection。"""
        await self._ensure_init()
        try:
            await self._create_text_collection()
            await self._create_image_collection()
        except Exception:
            pass  # 测试环境无 Milvus 时跳过

    async def _create_text_collection(self):
        """创建文本向量 Collection。"""
        from pymilvus import Collection, CollectionSchema, DataType, FieldSchema

        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=256),
            FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
            FieldSchema(name="kb_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="chunk_index", dtype=DataType.INT64),
            FieldSchema(name="language", dtype=DataType.VARCHAR, max_length=8),
            FieldSchema(name="file_type", dtype=DataType.VARCHAR, max_length=16),
            FieldSchema(name="char_count", dtype=DataType.INT64),
            FieldSchema(name="created_at", dtype=DataType.INT64),
        ]
        schema = CollectionSchema(fields, description="Text chunks for RAG")
        coll_name = settings.MILVUS_TEXT_COLLECTION

        try:
            Collection(coll_name)
        except Exception:
            Collection(coll_name, schema)
            # 创建 HNSW 索引
            coll = Collection(coll_name)
            from pymilvus import Index
            index_params = {
                "index_type": "HNSW",
                "metric_type": "COSINE",
                "params": {"M": 16, "efConstruction": 200},
            }
            coll.create_index("embedding", index_params)
            coll.load()

    async def _create_image_collection(self):
        """创建图片向量 Collection。"""
        from pymilvus import Collection, CollectionSchema, DataType, FieldSchema

        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=256),
            FieldSchema(name="image_caption", dtype=DataType.VARCHAR, max_length=65535),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
            FieldSchema(name="kb_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=64),
            FieldSchema(name="chunk_index", dtype=DataType.INT64),
            FieldSchema(name="language", dtype=DataType.VARCHAR, max_length=8),
            FieldSchema(name="storage_path", dtype=DataType.VARCHAR, max_length=1024),
            FieldSchema(name="created_at", dtype=DataType.INT64),
        ]
        schema = CollectionSchema(fields, description="Image chunks for RAG")
        coll_name = settings.MILVUS_IMAGE_COLLECTION

        try:
            Collection(coll_name)
        except Exception:
            Collection(coll_name, schema)
            coll = Collection(coll_name)
            from pymilvus import Index
            index_params = {
                "index_type": "HNSW",
                "metric_type": "COSINE",
                "params": {"M": 16, "efConstruction": 200},
            }
            coll.create_index("embedding", index_params)
            coll.load()

    async def insert_text_chunks(self, chunks: list[dict]) -> int:
        """批量插入文本向量。

        Args:
            chunks: [{id, chunk_text, embedding, kb_id, doc_id, chunk_index,
                      language, file_type, char_count, created_at}, ...]

        Returns:
            插入数量
        """
        await self._ensure_init()
        try:
            from pymilvus import Collection
            coll = Collection(settings.MILVUS_TEXT_COLLECTION)
            mr = coll.insert(chunks)
            coll.flush()
            return mr.insert_count
        except Exception:
            return 0

    async def delete_by_doc_id(self, doc_id: str) -> int:
        """按 doc_id 删除所有相关向量。"""
        await self._ensure_init()
        try:
            from pymilvus import Collection
            coll = Collection(settings.MILVUS_TEXT_COLLECTION)
            expr = f'doc_id == "{doc_id}"'
            entities = coll.query(expr=expr, output_fields=["id"])
            if entities:
                ids = [e["id"] for e in entities]
                coll.delete(expr)
                coll.flush()
                return len(ids)
            return 0
        except Exception:
            return 0

    async def search(
        self, query_embedding: list[float], kb_ids: list[str] | None = None,
        top_k: int = 20, similarity_threshold: float = 0.5,
    ) -> list[dict]:
        """向量检索。

        Args:
            query_embedding: 查询向量
            kb_ids: 限定知识库 ID 列表
            top_k: 返回数量
            similarity_threshold: 相似度阈值

        Returns:
            [{id, chunk_text, kb_id, doc_id, score, ...}, ...]
        """
        await self._ensure_init()
        try:
            from pymilvus import Collection
            coll = Collection(settings.MILVUS_TEXT_COLLECTION)

            search_params = {"metric_type": "COSINE", "params": {"ef": 100}}
            expr = None
            if kb_ids:
                kb_list = ', '.join(f'"{k}"' for k in kb_ids)
                expr = f"kb_id in [{kb_list}]"

            results = coll.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=["chunk_text", "kb_id", "doc_id", "chunk_index", "language"],
            )

            hits = []
            for hits_list in results:
                for hit in hits_list:
                    if hit.distance >= similarity_threshold:
                        hits.append({
                            "id": hit.id,
                            "chunk_text": hit.entity.get("chunk_text", ""),
                            "kb_id": hit.entity.get("kb_id", ""),
                            "doc_id": hit.entity.get("doc_id", ""),
                            "chunk_index": hit.entity.get("chunk_index", 0),
                            "language": hit.entity.get("language", "zh"),
                            "score": hit.distance,
                        })
            return hits
        except Exception:
            return []
