"""
分块编排服务。

统一对外接口：检测语言 → 分块 → 返回带元数据的结果。
"""

from app.services.language_service import LanguageService
from app.utils.text_splitter import TextSplitter


class ChunkingService:
    """分块服务。"""

    def __init__(self):
        self.splitter = TextSplitter()

    async def chunk_document(
        self, text: str, language: str | None = None,
        chunk_config: dict | None = None,
    ) -> list[dict]:
        """对文档文本进行分块。

        Args:
            text: 文档全文
            language: 语言（如果已知则跳过检测）
            chunk_config: KB 级分块配置覆盖（可选）

        Returns:
            [{chunk_index, chunk_text, char_count, language}, ...]
        """
        if not text.strip():
            return []

        # 语言检测
        if language is None:
            language = LanguageService.detect_document_language(text)

        # 分块
        if chunk_config:
            chunks = self.splitter.split_text(
                text, language,
                chunk_size=chunk_config.get("chunk_size"),
                chunk_overlap=chunk_config.get("chunk_overlap"),
            )
        else:
            chunks = self.splitter.split_text(text, language)

        # 构造结果
        results = []
        for i, ch in enumerate(chunks):
            chunk_lang = language
            if language == "mixed":
                chunk_lang = TextSplitter._guess_chunk_lang(ch)
            results.append({
                "chunk_index": i,
                "chunk_text": ch,
                "char_count": len(ch),
                "language": chunk_lang,
            })

        return results
