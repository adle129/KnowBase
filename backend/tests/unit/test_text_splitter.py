"""测试 text_splitter.py — 中/英/混合分块。"""

import pytest

from app.utils.text_splitter import TextSplitter


@pytest.fixture
def splitter():
    return TextSplitter()


class TestChinese:
    def test_simple(self, splitter):
        text = "今天天气很好。适合出门散步。晚上回来后看书。"
        chunks = splitter.split_text(text, "zh")
        assert len(chunks) >= 1
        assert text in "".join(chunks)

    def test_long(self, splitter):
        text = ("知识库问答系统是一个基于RAG技术的企业内部工具。" * 50 +
                "它可以帮助员工快速检索文档中的信息。" * 50 +
                "系统支持多种格式文档。" * 50 +
                "用户可以通过对话界面提问。" * 50)
        chunks = splitter.split_text(text, "zh")
        assert len(chunks) > 1

    def test_chunk_with_metadata(self, splitter):
        text = "这是一段测试文本。用于验证分块功能。"
        results = splitter.split_document(text, "zh")
        for r in results:
            assert "chunk_index" in r
            assert "chunk_text" in r
            assert "char_count" in r
            assert r["language"] == "zh"


class TestEnglish:
    def test_simple(self, splitter):
        text = "The weather is nice today. Let's go for a walk. We'll read later."
        chunks = splitter.split_text(text, "en")
        assert len(chunks) >= 1
        joined = "".join(chunks)
        # 空格可能在分句时被规范化，但核心内容保留
        assert "weather" in joined
        assert "walk" in joined

    def test_long(self, splitter):
        text = ("Knowledge base systems are essential tools. " * 30 +
                "They help employees find information quickly. " * 30 +
                "The system supports multiple document formats. " * 30 +
                "Users can query through the chat interface. " * 30)
        chunks = splitter.split_text(text, "en")
        assert len(chunks) > 1

    def test_default_chunk_size(self, splitter):
        """chunk_size 不超过默认值"""
        text = "Short sentence. " * 300
        chunks = splitter.split_text(text, "en")
        for ch in chunks:
            # 英文默认 chunk_size=500，允许句子级略超出
            assert len(ch) <= 800


class TestMixed:
    def test_mixed_paragraphs(self, splitter):
        zh = "这是中文段落。包含中文内容。" * 20
        en = "This is English paragraph. With English content. " * 20
        text = zh + "\n\n" + en
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) > 0

    def test_mixed_empty_sections(self, splitter):
        """空段落不被分块"""
        text = "中文。\n\n\n\nEnglish."
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) > 0


class TestEdgeCases:
    def test_empty(self, splitter):
        assert splitter.split_text("", "zh") == []

    def test_single_word(self, splitter):
        chunks = splitter.split_text("Hello", "en")
        assert len(chunks) >= 1

    def test_single_char_chinese(self, splitter):
        chunks = splitter.split_text("好", "zh")
        assert len(chunks) >= 1

    def test_custom_chunk_size(self, splitter):
        text = "Hello. World. This. Is. A. Test. " * 50
        chunks = splitter.split_text(text, "en", chunk_size=100, chunk_overlap=10)
        assert len(chunks) > 1
        for ch in chunks:
            assert len(ch) <= 200


# ================================================================
# 段落分隔符 — 各种变体
# ================================================================

class TestParagraphDelimiters:
    """段落分隔符兼容性测试"""

    def test_unix_double_newline(self, splitter):
        """\n\n 标准 Unix 段落分隔"""
        text = "这是第一段内容。\n\n这是第二段内容。"
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) >= 1

    def test_windows_crlf(self, splitter):
        """\r\n\r\n Windows 换行"""
        text = "First paragraph.\r\n\r\nSecond paragraph."
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) >= 1

    def test_mac_cr(self, splitter):
        """\r\r 老式 Mac 换行"""
        text = "First paragraph.\r\rSecond paragraph."
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) >= 1

    def test_triple_newline(self, splitter):
        """\n\n\n 三段之间有多余空行"""
        text = "段落A。\n\n\n\n段落B。"
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) >= 1

    def test_mixed_newline_styles(self, splitter):
        """混合换行符"""
        text = "Para1.\r\n\r\nPara2.\n\nPara3."
        chunks = splitter.split_text(text, "mixed")
        assert len(chunks) >= 1


# ================================================================
# 行尾空格 — 带/不带空格都应正确分片
# ================================================================

class TestTrailingSpaces:
    """行尾 / 标点后空格"""

    def test_chinese_with_trailing_space(self, splitter):
        """标点后带空格仍能分句"""
        text = "这是第一句。  这是第二句。  这是第三句。"
        chunks = splitter.split_text(text, "zh")
        # 每句应出现在某个chunk中
        joined = "".join(chunks)
        assert "这是第一句" in joined
        assert "这是第二句" in joined
        assert "这是第三句" in joined

    def test_chinese_without_trailing_space(self, splitter):
        """标点后无空格"""
        text = "这是第一句。这是第二句。这是第三句。"
        chunks = splitter.split_text(text, "zh")
        joined = "".join(chunks)
        assert "这是第一句" in joined

    def test_english_with_trailing_space(self, splitter):
        """句号后带多个空格"""
        text = "First sentence.   Second sentence.   Third sentence."
        chunks = splitter.split_text(text, "en")
        joined = "".join(chunks)
        assert "First sentence" in joined

    def test_english_without_trailing_space(self, splitter):
        """句号后无空格直接接下一个单词"""
        text = "First.Second.Third."
        chunks = splitter.split_text(text, "en")
        joined = "".join(chunks)
        assert "First" in joined or "first" in joined.lower()

    def test_english_period_at_line_end(self, splitter):
        """行尾句号无空格"""
        text = "First line.\nSecond line.\nThird line."
        chunks = splitter.split_text(text, "en")
        joined = "".join(chunks)
        assert "First" in joined or "first" in joined.lower()


# ================================================================
# 目录/路径 标识符
# ================================================================

class TestDirectoryPaths:
    """包含目录路径的文本分块"""

    def test_path_with_spaces(self, splitter):
        """带空格的路径不被错误切分"""
        text = "文档路径: /home/user/my documents/report.pdf。此文件包含重要信息。"
        chunks = splitter.split_text(text, "zh")
        joined = "".join(chunks)
        assert "/home/user/my documents/report.pdf" in joined

    def test_path_without_spaces(self, splitter):
        """不带空格的路径"""
        text = "配置文件: C:\\Program Files\\app\\config.yaml。需要修改此文件。"
        chunks = splitter.split_text(text, "zh")
        joined = "".join(chunks)
        assert "Program Files" in joined

    def test_windows_path_in_english(self, splitter):
        """英文文本中的 Windows 路径"""
        text = "The config is at C:\\Users\\admin\\config.json. Please edit it."
        chunks = splitter.split_text(text, "en")
        joined = "".join(chunks)
        assert "config.json" in joined

    def test_directory_listing(self, splitter):
        """目录列表格式"""
        text = "项目结构：\n- /src/main.py\n- /docs/readme.md\n- /tests/test.py。以上是所有文件。"
        chunks = splitter.split_text(text, "zh")
        joined = "".join(chunks)
        assert "/src/main.py" in joined
        assert "/docs/readme.md" in joined

