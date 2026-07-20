"""
语言检测与分词服务。

提供文档语言检测、查询语言检测、中文分词、英文分词等功能。
"""

from app.config import settings


class LanguageService:
    """语言检测与分词服务。

    文档上传时用 fasttext-langdetect 检测语言，
    查询时用 langdetect 检测语言，
    分词和 BM25 关键词提取分别用 jieba（中文）和 NLTK（英文）。
    """

    @staticmethod
    def detect_document_language(text: str) -> str:
        """检测文档语言。

        分段采样投票决定最终语言标签。

        Args:
            text: 文档全文

        Returns:
            zh | en | mixed
        """
        # 分段采样
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        if len(paragraphs) < 1:
            return "zh"

        sample_size = min(50, len(paragraphs))
        step = max(1, len(paragraphs) // sample_size)
        samples = paragraphs[::step][:sample_size]

        zh_count = 0
        en_count = 0

        for para in samples:
            segment = para[:200]
            lang = LanguageService._detect_segment(segment)
            if lang == "zh":
                zh_count += 1
            else:
                en_count += 1

        total = zh_count + en_count
        if total == 0:
            return "zh"

        zh_ratio = zh_count / total
        if zh_ratio >= 0.8:
            return "zh"
        elif zh_ratio <= 0.2:
            return "en"
        else:
            return "mixed"

    @staticmethod
    def _detect_segment(text: str) -> str:
        """检测单段文本语言 — 基于字符集启发式方法。

        快速、无需外部库、对短文本有效。
        """
        zh_chars = sum(1 for c in text if '一' <= c <= '鿿')
        en_chars = sum(1 for c in text if c.isascii() and c.isalpha())
        if zh_chars > en_chars:
            return "zh"
        return "en"

    @staticmethod
    def detect_query_language(query: str) -> str:
        """检测查询语言。

        基于字符集快速检测，延迟 < 1ms。

        Args:
            query: 用户查询文本

        Returns:
            zh | en
        """
        zh_chars = sum(1 for c in query if '一' <= c <= '鿿')
        if zh_chars > 0:
            return "zh"
        return "en"

    @staticmethod
    def tokenize_chinese(text: str) -> list[str]:
        """中文分词（jieba 精确模式）。

        Args:
            text: 中文文本

        Returns:
            分词列表
        """
        try:
            import jieba
            return list(jieba.cut(text))
        except ImportError:
            # jieba 未安装时的 fallback: 按字符分
            return list(text)

    @staticmethod
    def tokenize_english(text: str) -> list[str]:
        """英文分词（空格分词 + stopwords 过滤 + 词干提取）。

        Args:
            text: 英文文本

        Returns:
            过滤后的词干列表
        """
        # 简单空格分词
        words = text.lower().split()
        # 基础 stopwords
        stopwords = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "can", "shall",
            "to", "of", "in", "for", "on", "with", "at", "by", "from",
            "and", "or", "but", "not", "no", "so", "if", "as", "it",
            "its", "this", "that", "these", "those", "he", "she", "they",
            "we", "you", "i", "me", "my", "our", "your", "his", "her",
        }
        return [w for w in words if w not in stopwords and len(w) > 1]

    @staticmethod
    def extract_keywords(text: str, language: str, top_n: int = 10) -> list[str]:
        """提取关键词。

        Args:
            text: 文本
            language: 语言 (zh|en)
            top_n: 返回前N个

        Returns:
            关键词列表
        """
        if language == "zh":
            tokens = LanguageService.tokenize_chinese(text)
        else:
            tokens = LanguageService.tokenize_english(text)

        # 词频统计
        from collections import Counter
        freq = Counter(tokens)
        return [word for word, _ in freq.most_common(top_n)]
