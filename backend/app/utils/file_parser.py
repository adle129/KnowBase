"""
多格式文件解析器。

支持: PDF / Word(.docx) / Excel(.xlsx) / PPT(.pptx) / TXT / 图片
"""

from pathlib import Path


class FileParser:
    """文件解析器。

    根据文件类型选用对应的解析库提取纯文本。
    PDF 扫描版和图片使用 PaddleOCR（由 ocr_service 处理）。
    """

    @staticmethod
    async def parse(file_path: str | Path, file_type: str) -> str:
        """解析文件为纯文本。

        Args:
            file_path: 文件路径
            file_type: 文件类型 — pdf|docx|xlsx|pptx|txt|png|jpg|jpeg

        Returns:
            提取的纯文本
        """
        file_type = file_type.lower().lstrip(".")
        parser_map = {
            "pdf": FileParser._parse_pdf,
            "docx": FileParser._parse_docx,
            "xlsx": FileParser._parse_xlsx,
            "pptx": FileParser._parse_pptx,
            "txt": FileParser._parse_txt,
            "png": FileParser._parse_image,
            "jpg": FileParser._parse_image,
            "jpeg": FileParser._parse_image,
        }
        parser = parser_map.get(file_type, FileParser._parse_txt)
        return await parser(str(file_path))

    @staticmethod
    async def _parse_pdf(path: str) -> str:
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(path)
            texts = [page.get_text() for page in doc]
            doc.close()
            return "\n\n".join(texts)
        except ImportError:
            return f"[PyMuPDF 未安装，无法解析 PDF: {path}]"

    @staticmethod
    async def _parse_docx(path: str) -> str:
        try:
            from docx import Document
            doc = Document(path)
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            return f"[python-docx 未安装，无法解析 Word: {path}]"

    @staticmethod
    async def _parse_xlsx(path: str) -> str:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(path, data_only=True)
            rows = []
            for sheet in wb.worksheets:
                rows.append(f"--- Sheet: {sheet.title} ---")
                for row in sheet.iter_rows(values_only=True):
                    rows.append("\t".join(str(c) if c else "" for c in row))
            return "\n".join(rows)
        except ImportError:
            return f"[openpyxl 未安装，无法解析 Excel: {path}]"

    @staticmethod
    async def _parse_pptx(path: str) -> str:
        try:
            from pptx import Presentation
            prs = Presentation(path)
            texts = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        texts.append(shape.text_frame.text)
            return "\n\n".join(texts)
        except ImportError:
            return f"[python-pptx 未安装，无法解析 PPT: {path}]"

    @staticmethod
    async def _parse_txt(path: str) -> str:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    async def _parse_image(path: str) -> str:
        """图片通过 OCR 识别，此处返回占位文本。

        实际 OCR 在 ocr_service.py 中处理。
        """
        return f"[图片文件，需 OCR 识别: {path}]"
