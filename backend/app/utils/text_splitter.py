"""
语言感知文本分块器。

中文分块：按句号/问号/感叹号分隔，chunk_size=800，overlap=100
英文分块：按 .!? 分隔，chunk_size=500，overlap=50
混合文档：段落级分别处理
"""

import re
from typing import Callable

from app.config import settings


class TextSplitter:
    """语言感知分块器。

    Attributes:
        sentencizers: 语言→句子分割函数的映射
    """

    def __init__(self):
        self._sentencizers: dict[str, Callable] = {
            "zh": self._split_sentences_chinese,
            "en": self._split_sentences_english,
        }

    # ================================================================
    # 公共接口
    # ================================================================

    def split_text(
        self, text: str, language: str = "zh",
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> list[str]:
        """分块主入口。

        Args:
            text: 原始文本
            language: 语言 (zh|en|mixed)
            chunk_size: 覆盖默认 chunk_size
            chunk_overlap: 覆盖默认 overlap

        Returns:
            分块文本列表
        """
        if language == "mixed":
            return self._split_mixed(text, chunk_size, chunk_overlap)

        return self._split_single_language(text, language, chunk_size, chunk_overlap)

    def split_document(
        self, text: str, language: str,
    ) -> list[dict]:
        """分块并返回带元数据的结果。

        Args:
            text: 原始文本
            language: 语言

        Returns:
            [{chunk_index, chunk_text, char_count, language}, ...]
        """
        chunks = self.split_text(text, language)
        return [
            {
                "chunk_index": i,
                "chunk_text": ch,
                "char_count": len(ch),
                "language": language if language != "mixed" else self._guess_chunk_lang(ch),
            }
            for i, ch in enumerate(chunks)
        ]

    # ================================================================
    # 单语言分块
    # ================================================================

    def _split_single_language(
        self, text: str, language: str,
        chunk_size: int | None, chunk_overlap: int | None,
    ) -> list[str]:
        """单语言分块。"""
        cs = chunk_size or (
            settings.CHUNK_SIZE_ZH if language == "zh" else settings.CHUNK_SIZE_EN
        )
        ov = chunk_overlap or (
            settings.CHUNK_OVERLAP_ZH if language == "zh" else settings.CHUNK_OVERLAP_EN
        )
        min_cs = (
            settings.MIN_CHUNK_SIZE_ZH if language == "zh" else settings.MIN_CHUNK_SIZE_EN
        )

        sentencizer = self._sentencizers.get(language, self._split_sentences_english)
        sentences = sentencizer(text)

        return self._merge_sentences(sentences, cs, ov, min_cs)

    # ================================================================
    # 混合语言分块
    # ================================================================

    def _split_mixed(
        self, text: str,
        chunk_size: int | None, chunk_overlap: int | None,
    ) -> list[str]:
        """混合语言：段落级分别处理。

        支持 \n\n, \r\n\r\n, \r\r 等段落分隔符。
        """
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        paragraphs = re.split(r"\n{2,}", normalized)
        all_chunks = []

        for para in paragraphs:
            if not para.strip():
                continue
            lang = self._guess_chunk_lang(para)
            chunks = self._split_single_language(para, lang, chunk_size, chunk_overlap)
            for ch in chunks:
                all_chunks.append(ch)

        return all_chunks

    # ================================================================
    # 句子分割器
    # ================================================================

    @staticmethod
    def _split_sentences_chinese(text: str) -> list[str]:
        """中文句子分割 — 按 。！？； 切分。"""
        # 统一换行符
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = normalized.split("\n")
        raw: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                if raw:
                    raw[-1] += "\n"
                continue
            # 按中文标点切分（标点后跟随）
            parts = re.split(r"(?<=[。！？；])", stripped)
            raw.extend(p.strip() for p in parts if p.strip())
        return raw

    @staticmethod
    def _split_sentences_english(text: str) -> list[str]:
        """英文句子分割 — 按 .!? 后跟空格/换行/行尾切分。"""
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = normalized.split("\n")
        raw: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                if raw:
                    raw[-1] += "\n"
                continue
            # 按英文标点后跟空格或行尾切分
            parts = re.split(r"(?<=[.!?])(?:\s+|$)", stripped)
            raw.extend(p.strip() for p in parts if p.strip())
        return raw

    # ================================================================
    # 合并
    # ================================================================

    @staticmethod
    def _merge_sentences(
        sentences: list[str],
        chunk_size: int, overlap: int, min_size: int,
    ) -> list[str]:
        """按句子合并为 chunk。

        保证不在句子中间切断，overlap 为前一个 chunk 末尾句。
        如果单个句子超过 chunk_size，强制按字符切割。
        """
        if not sentences:
            return []

        chunks: list[str] = []
        current: list[str] = []
        current_len = 0

        for sent in sentences:
            sl = len(sent)

            # 单句超长时强制按 chunk_size 拆分
            if sl > chunk_size:
                # 先保存当前累积的
                if current:
                    chunks.append("".join(current))
                    current = []
                    current_len = 0
                # 按 chunk_size 切割长句
                for i in range(0, sl, chunk_size - overlap):
                    piece = sent[i:i + chunk_size]
                    if piece.strip():
                        chunks.append(piece)
                continue

            # 如果当前 chunk 加上这句会超过限制且已经有内容
            if current_len + sl > chunk_size and current_len >= min_size:
                chunks.append("".join(current))
                # overlap: 保留最后几个句子
                ov_text = "".join(current)
                ov_chars = ov_text[-overlap:] if len(ov_text) > overlap else ov_text
                current = [ov_chars] if ov_chars else []
                current_len = len(ov_chars)

            current.append(sent)
            current_len += sl

        # 最后一个 chunk
        if current:
            final = "".join(current)
            if final.strip():
                chunks.append(final)

        return chunks

    @staticmethod
    def _guess_chunk_lang(text: str) -> str:
        """快速猜测文本语言。"""
        zh = sum(1 for c in text if '一' <= c <= '鿿')
        en = sum(1 for c in text if c.isascii() and c.isalpha())
        return "zh" if zh > en else "en"
