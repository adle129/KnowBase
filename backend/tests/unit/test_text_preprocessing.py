"""测试文本预处理 — 清洗、去噪、特殊字符、HTML/Markdown。"""

import re

import pytest


class TextCleaner:
    """简易文本清洗器（模拟 RAG pipeline 的预处理步骤）"""

    @staticmethod
    def strip_html(text: str) -> str:
        return re.sub(r"<[^>]+>", "", text)

    @staticmethod
    def strip_markdown(text: str) -> str:
        # 去除常见 Markdown 语法
        t = re.sub(r"#{1,6}\s*", "", text)          # 标题
        t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)       # 粗体
        t = re.sub(r"\*(.+?)\*", r"\1", t)           # 斜体
        t = re.sub(r"`{1,3}[^`]*`{1,3}", "", t)     # 代码块/行内代码
        t = re.sub(r"!\[.*?\]\(.*?\)", "", t)         # 图片
        t = re.sub(r"\[(.+?)\]\(.*?\)", r"\1", t)     # 链接
        t = re.sub(r"[-*+]\s+", "", t)               # 列表项
        t = re.sub(r"\n{3,}", "\n\n", t)              # 多余换行
        return t

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """规范化空白字符"""
        t = text.replace("\r\n", "\n").replace("\r", "\n")
        t = re.sub(r"[ \t]+", " ", t)                # 多个空格/tab → 单空格
        t = re.sub(r"\n{3,}", "\n\n", t)              # 多个换行 → 双换行
        t = re.sub(r"^\s+", "", t)                    # 开头空白
        t = re.sub(r"\s+$", "", t)                    # 结尾空白
        return t

    @staticmethod
    def remove_control_chars(text: str) -> str:
        """移除不可见控制字符（保留常用空白）"""
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    @staticmethod
    def clean(text: str) -> str:
        """完整清洗管线"""
        t = TextCleaner.strip_html(text)
        t = TextCleaner.strip_markdown(t)
        t = TextCleaner.remove_control_chars(t)
        t = TextCleaner.normalize_whitespace(t)
        return t


# ================================================================
# HTML/Markdown 清洗
# ================================================================

class TestStripHtml:
    """HTML标签清洗"""
    def test_simple_tag(self):
        """<p>hello</p> --> hello"""
        assert TextCleaner.strip_html("<p>hello</p>") == "hello"

    def test_nested_tags(self):
        """嵌套标签: 去除所有标签保留text"""
        result = TextCleaner.strip_html("<div><span>text</span></div>")
        assert "text" in result
        assert "<" not in result

    def test_with_attributes(self):
        """带属性标签: 去除标签保留link文字"""
        result = TextCleaner.strip_html('<a href="http://x.com">link</a>')
        assert result.strip() == "link"

    def test_no_tags(self):
        """纯文本不变"""
        assert TextCleaner.strip_html("plain text") == "plain text"


class TestStripMarkdown:
    """Markdown语法清洗"""
    def test_headers(self):
        """Markdown标题: 去除##保留标题文字"""
        result = TextCleaner.strip_markdown("## 标题\n内容")
        assert "标题" in result
        assert "##" not in result

    def test_bold_italic(self):
        """粗体+斜体: 去除**和*标记"""
        result = TextCleaner.strip_markdown("**bold** and *italic*")
        assert "bold" in result
        assert "italic" in result
        assert "**" not in result

    def test_links(self):
        """链接: 保留文字,去除URL"""
        result = TextCleaner.strip_markdown("[click here](http://x.com)")
        assert "click here" in result
        assert "http" not in result

    def test_code_blocks(self):
        """代码块: 完全移除"""
        result = TextCleaner.strip_markdown("```python\nprint('hi')\n```")
        assert "python" not in result
        assert result.strip() == ""


# ================================================================
# 空白字符规范化
# ================================================================

class TestNormalizeWhitespace:
    """空白字符规范化"""
    def test_multiple_spaces(self):
        """多空格 --> 单空格"""
        result = TextCleaner.normalize_whitespace("hello    world")
        assert result == "hello world"

    def test_tabs(self):
        """Tab --> 单空格"""
        result = TextCleaner.normalize_whitespace("hello\t\tworld")
        assert result == "hello world"

    def test_excess_newlines(self):
        """多余换行 --> 合并"""
        result = TextCleaner.normalize_whitespace("line1\n\n\n\nline2")
        assert "\n\n\n" not in result

    def test_leading_trailing(self):
        """首尾空白 --> 去除"""
        result = TextCleaner.normalize_whitespace("  \n  hello  \n  ")
        assert result == "hello"


# ================================================================
# 控制字符过滤
# ================================================================

class TestControlChars:
    """控制字符过滤"""
    def test_null_byte(self):
        """空字节被过滤"""
        result = TextCleaner.remove_control_chars("hel\x00lo")
        assert "\x00" not in result

    def test_bell_char(self):
        """响铃符被过滤"""
        result = TextCleaner.remove_control_chars("hello\x07world")
        assert "\x07" not in result

    def test_regular_text_unchanged(self):
        """普通文本不变"""
        assert TextCleaner.remove_control_chars("hello world") == "hello world"


# ================================================================
# 特殊输入 — 边界 & 恶意
# ================================================================

class TestSpecialInputs:
    """特殊输入 -- Emoji/SQL注入/边界"""
    def test_emoji(self):
        """Emoji 不被清洗掉（含语义信息）"""
        result = TextCleaner.clean("hello 😀 world 🚀 !")
        assert "😀" in result

    def test_sql_injection(self):
        """SQL 注入文本不被错误处理"""
        text = "SELECT * FROM users WHERE 1=1; DROP TABLE users;"
        result = TextCleaner.clean(text)
        assert "SELECT" in result  # 应保留原文本
        assert "DROP" in result

    def test_special_symbols(self):
        """保留有意义的特殊符号"""
        symbols = "API 123 @#￥%…&*（）——+"
        result = TextCleaner.clean(symbols)
        assert len(result) > 0

    def test_only_whitespace(self):
        """全空白文本 → 清洗后为空"""
        result = TextCleaner.clean("   \n\n   \t   ")
        assert result.strip() == ""

    def test_empty(self):
        """空字符串返回空"""
        assert TextCleaner.clean("") == ""

    def test_very_long_text(self):
        """超长文本不崩溃"""
        text = "hello world. " * 1000
        result = TextCleaner.clean(text)
        assert len(result) > 0

    def test_mixed_chinese_english_numbers(self):
        """混合中英数字全部保留"""
        text = "API接口 v2.0 支持中英文混合 123 测试"
        result = TextCleaner.clean(text)
        assert "API" in result
        assert "中英文" in result
        assert "123" in result
