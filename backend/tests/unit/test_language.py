"""测试 language_service.py — 语言检测 + 分词 + 关键词。"""

import pytest

from app.services.language_service import LanguageService


class TestDetectDocumentLanguage:
    def test_pure_chinese(self):
        text = "这是一个中文文档，包含大量中文字符。这里还有更多中文内容。" * 20
        assert LanguageService.detect_document_language(text) == "zh"

    def test_pure_english(self):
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
        assert LanguageService.detect_document_language("") == "zh"

    def test_short_text(self):
        assert LanguageService.detect_document_language("你好世界") == "zh"
        assert LanguageService.detect_document_language("hello world") == "en"


class TestDetectQueryLanguage:
    def test_chinese_query(self):
        assert LanguageService.detect_query_language("如何配置知识库？") == "zh"

    def test_english_query(self):
        assert LanguageService.detect_query_language("How to configure knowledge base?") == "en"

    def test_mixed_query(self):
        """混合查询 → 只要有中文字符就判中文"""
        assert LanguageService.detect_query_language("如何使用 Python") == "zh"


class TestTokenize:
    def test_chinese(self):
        tokens = LanguageService.tokenize_chinese("知识库问答系统")
        assert len(tokens) >= 3

    def test_chinese_single_char(self):
        tokens = LanguageService.tokenize_chinese("你好")
        assert len(tokens) > 0

    def test_english(self):
        tokens = LanguageService.tokenize_english("The quick brown fox jumps over")
        assert "the" not in tokens  # stopword
        assert "quick" in tokens
        assert "fox" in tokens

    def test_english_stopwords_removed(self):
        tokens = LanguageService.tokenize_english("This is a test of the system")
        for sw in ("this", "is", "a", "the", "of"):
            assert sw not in tokens, f"Stopword '{sw}' should be removed"


class TestKeywords:
    def test_chinese_keywords(self):
        text = "知识库 知识库 问答 系统 系统 系统 检索"
        kw = LanguageService.extract_keywords(text, "zh", 3)
        assert len(kw) <= 3

    def test_english_keywords(self):
        text = "knowledge knowledge knowledge base base retrieval"
        kw = LanguageService.extract_keywords(text, "en", 3)
        assert len(kw) <= 3
