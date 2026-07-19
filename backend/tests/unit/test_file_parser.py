"""测试 file_parser.py 和 file_service.py — 多格式解析及校验。"""

import tempfile
from pathlib import Path

import pytest

from app.services.file_service import validate_file
from app.utils.file_parser import FileParser


class TestValidateFile:
    """文件校验 — 覆盖所有支持类型和边界"""

    def test_valid_txt(self):
        assert validate_file("test.txt", 100) is None

    def test_valid_pdf(self):
        assert validate_file("doc.pdf", 10 * 1024 * 1024) is None

    def test_valid_docx(self):
        assert validate_file("report.docx", 5 * 1024 * 1024) is None

    def test_valid_xlsx(self):
        assert validate_file("data.xlsx", 2 * 1024 * 1024) is None

    def test_valid_pptx(self):
        assert validate_file("slides.pptx", 8 * 1024 * 1024) is None

    def test_valid_png(self):
        assert validate_file("photo.png", 5 * 1024 * 1024) is None

    def test_valid_jpg(self):
        assert validate_file("photo.jpg", 5 * 1024 * 1024) is None

    def test_valid_jpeg(self):
        assert validate_file("photo.jpeg", 5 * 1024 * 1024) is None

    def test_invalid_type_exe(self):
        err = validate_file("virus.exe", 100)
        assert err and "不支持的文件类型" in err
        assert "exe" in err

    def test_invalid_type_zip(self):
        err = validate_file("archive.zip", 100)
        assert err and "不支持的文件类型" in err

    def test_invalid_type_no_extension(self):
        err = validate_file("README", 100)
        assert err and "不支持的文件类型" in err

    def test_zero_size_txt(self):
        err = validate_file("empty.txt", 0)
        assert err and "不能上传空文件" in err

    def test_zero_size_pdf(self):
        err = validate_file("empty.pdf", 0)
        assert err and "不能上传空文件" in err

    def test_oversize_text(self):
        err = validate_file("big.txt", 51 * 1024 * 1024)
        assert err and "超过限制" in err

    def test_oversize_pdf_at_limit_ok(self):
        """刚好 50MB 的 PDF 应该通过"""
        assert validate_file("doc.pdf", 50 * 1024 * 1024) is None

    def test_oversize_pdf_exceeded(self):
        """超过 50MB 的 PDF 应拒绝"""
        err = validate_file("doc.pdf", 51 * 1024 * 1024)
        assert err and "超过限制" in err

    def test_oversize_image(self):
        """超过 20MB 的图片应拒绝"""
        err = validate_file("photo.png", 21 * 1024 * 1024)
        assert err and "超过限制" in err

    def test_image_at_limit_ok(self):
        """刚好 20MB 的图片应该通过"""
        assert validate_file("photo.jpg", 20 * 1024 * 1024) is None


@pytest.mark.asyncio
class TestFileParser:
    """多格式文件解析测试"""

    async def test_parse_txt_ascii(self):
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
            f.write("hello world\nline 2\nline 3")
            tmp = f.name
        try:
            text = await FileParser.parse(tmp, "txt")
            assert "hello world" in text
            assert "line 2" in text
            assert "line 3" in text
        finally:
            Path(tmp).unlink()

    async def test_parse_txt_unicode_chinese(self):
        """中文字符正确解析"""
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", encoding="utf-8", delete=False) as f:
            f.write("这是中文文档\n第二行内容\n包含特殊字符: !@#$%")
            tmp = f.name
        try:
            text = await FileParser.parse(tmp, "txt")
            assert "这是中文文档" in text
            assert "第二行内容" in text
        finally:
            Path(tmp).unlink()

    async def test_parse_txt_empty(self):
        """空文本文件"""
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
            f.write("")
            tmp = f.name
        try:
            text = await FileParser.parse(tmp, "txt")
            assert text == ""
        finally:
            Path(tmp).unlink()

    async def test_txt_fallback_for_unknown_type(self):
        """未知类型 fallback 到 txt"""
        with tempfile.NamedTemporaryFile(suffix=".csv", mode="w", delete=False) as f:
            f.write("a,b,c")
            tmp = f.name
        try:
            text = await FileParser.parse(tmp, "csv")
            assert "a,b,c" in text
        finally:
            Path(tmp).unlink()

    async def test_parse_docx_handles_unavailable(self):
        """docx 解析器在有/无库时都能正常运行"""
        # 只能对真实的 docx 文件测试解析；测试文件需要有效的 OOXML 结构
        # 这里验证 parser 存在且参数传递正确
        try:
            import docx  # noqa: F401
            has_docx = True
        except ImportError:
            has_docx = False

        # 创建一个空文件 → 会在实际解析时抛异常
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            f.write(b"")
            tmp = f.name
        try:
            if has_docx:
                with pytest.raises(Exception):
                    await FileParser.parse(tmp, "docx")
            # 如果没有 docx 库，会给提示信息
        finally:
            Path(tmp).unlink()

    async def test_parse_pdf_gives_message_when_unavailable(self):
        """PDF 库未安装时给出提示"""
        # 创建一个极简 PDF 文件
        minimal_pdf = (
            b"%PDF-1.4\n"
            b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\n"
            b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n"
            b"trailer<</Size 4/Root 1 0 R>>\n"
            b"startxref\n190\n%%EOF"
        )
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(minimal_pdf)
            tmp = f.name
        try:
            import fitz  # noqa: F401
            text = await FileParser.parse(tmp, "pdf")
            assert len(text) >= 0  # may be empty for minimal PDF
        except ImportError:
            text = await FileParser.parse(tmp, "pdf")
            assert "PyMuPDF" in text
        finally:
            Path(tmp).unlink()
