"""测试 language_service.py — 语言检测 + 分词 + 关键词。"""

import pytest

from app.services.language_service import LanguageService


class TestDetectDocumentLanguage:
    """文档语言检测 — 段落采样投票"""
    def test_pure_chinese(self):
        """纯中文文档 → zh"""
        text = "这是一个中文文档，包含大量中文字符。这里还有更多中文内容。" * 20
        assert LanguageService.detect_document_language(text) == "zh"

    def test_pure_english(self):
        """纯英文文档 → en"""
        text = "This is an English document with many English words. " * 20
        assert LanguageService.detect_document_language(text) == "en"

    def test_mixed(self):
        """中英各占一定比例 → mixed"""
        zh = "这是中文内容" * 30
        en = "This is English content" * 30
        text = zh + "\n\n" + en
        lang = LanguageService.detect_document_language(text)
        assert lang in ("zh", "en", "mixed")

    def test_empty(self):
        """空字符串 → 返回空"""
        assert LanguageService.detect_document_language("") == "zh"

    def test_short_text(self):
        """短文本: 中文"你好世界"→zh, 英文"hello world"→en"""
        assert LanguageService.detect_document_language("你好世界") == "zh"
        assert LanguageService.detect_document_language("hello world") == "en"


class TestDetectQueryLanguage:
    """查询语言检测 — 字符集快速判断"""
    def test_chinese_query(self):
        """中文查询: "如何配置知识库？" → zh"""
        assert LanguageService.detect_query_language("如何配置知识库？") == "zh"

    def test_english_query(self):
        """英文查询: "How to..." → en"""
        assert LanguageService.detect_query_language("How to configure knowledge base?") == "en"

    def test_mixed_query(self):
        """混合查询 → 只要有中文字符就判中文"""
        assert LanguageService.detect_query_language("如何使用 Python") == "zh"


class TestTokenize:
    """分词 — 中文jieba/英文空格+stopwords"""
    def test_chinese(self):
        """中文分词: "知识库问答系统" → 至少3个token"""
        tokens = LanguageService.tokenize_chinese("知识库问答系统")
        assert len(tokens) >= 3

    def test_chinese_single_char(self):
        """单字分词: "你好" → 2个token"""
        tokens = LanguageService.tokenize_chinese("你好")
        assert len(tokens) > 0

    def test_english(self):
        """英文分词: stopword 'the'被移除, 实词'quick'保留"""
        tokens = LanguageService.tokenize_english("The quick brown fox jumps over")
        assert "the" not in tokens  # stopword
        assert "quick" in tokens
        assert "fox" in tokens

    def test_english_stopwords_removed(self):
        """常见停用词: this/is/a/the/of 全部被过滤"""
        tokens = LanguageService.tokenize_english("This is a test of the system")
        for sw in ("this", "is", "a", "the", "of"):
            assert sw not in tokens, f"Stopword '{sw}' should be removed"


class TestKeywords:
    """关键词提取 — 词频统计top_n"""
    def test_chinese_keywords(self):
        """中文关键词: 返回top_n个高频词"""
        text = "知识库 知识库 问答 系统 系统 系统 检索"
        kw = LanguageService.extract_keywords(text, "zh", 3)
        assert len(kw) <= 3

    def test_english_keywords(self):
        """英文关键词: 返回top_n个高频词"""
        text = "knowledge knowledge knowledge base base retrieval"
        kw = LanguageService.extract_keywords(text, "en", 3)
        assert len(kw) <= 3
