# -*- coding: utf-8 -*-
"""اختبارات علامات الصفحات والشرائح والأوراق عبر كل خلفيات القراءة — نظام #5.

البند من سجل التدقيق: «التحقق من علامات الصفحات والشرائح مع جميع الخلفيات؛
مرجع PDF الحالي خاص بقارئ py[pdf]». هذه المصفوفة تثبت المرجع الموحد:

1) pypdf: علامات [صفحة N] لكل صفحة نصية (مع تخطي الفارغة دون كسر الترقيم).
2) docling: ترويسة إثبات [قراءة PDF عبر Docling | صفحات: N] — تصدير
   Markdown في docling لا يحفظ حدود الصفحات، فالترويسة بعدد الصفحات
   الفعلي توحّد المرجع مع pypdf دون اختراع واجهة أعلى غير مضمونة؛
   وتُحذف الترويسة بأمان إن غاب عدّاد الصفحات من كائن المستند.
3) PPTX: علامات [الشريحة N] لكل شريحة قبل نصوصها.
4) XLSX: علامات [ورقة: الاسم] لكل ورقة (حتى الفارغة منها).

كلها بأجسام مزيفة: بلا ملفات حقيقية ولا شبكة ولا خلفيات مثبتة.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب) —
أوامر التشغيل على Windows بعد الدمج:
    set QT_QPA_PLATFORM=offscreen
    python -m pytest tests/test_page_slide_markers_all_backends_s5.py -v
"""
from __future__ import annotations

import sys
import types
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for candidate in (str(ROOT), str(CORE)):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

import lok_capabilities as cap  # noqa: E402
from lok_capabilities import DocumentReader  # noqa: E402


# --------------------------------------------------------------- 1) pypdf
def test_pypdf_backend_emits_page_markers(monkeypatch, tmp_path):
    class FakePage:
        def __init__(self, text):
            self._text = text

        def extract_text(self):
            return self._text

    class FakePdfReader:
        def __init__(self, _path, strict=False):
            self.pages = [FakePage("أولى"), FakePage(""), FakePage("أخيرة")]

    monkeypatch.setitem(sys.modules, "pypdf", SimpleNamespace(PdfReader=FakePdfReader))
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"%PDF fixture")

    extracted = DocumentReader._read_pdf(pdf)

    assert "[صفحة 1]\nأولى" in extracted
    assert "[صفحة 3]\nأخيرة" in extracted
    assert "[صفحة 2]" not in extracted  # الصفحة الفارغة لا تكسر الترقيم


# -------------------------------------------------------------- 2) docling
def _install_fake_docling(monkeypatch, *, document):
    """وحدة docling مزيفة: مستند بعنصرين فقط — pages وexport_to_markdown."""
    base_models = types.ModuleType("docling.datamodel.base_models")
    base_models.InputFormat = SimpleNamespace(name="PDF")
    pipeline_options = types.ModuleType("docling.datamodel.pipeline_options")
    pipeline_options.PdfPipelineOptions = lambda **kwargs: SimpleNamespace(**kwargs)
    document_converter = types.ModuleType("docling.document_converter")
    captured = {}

    class FakeConverter:
        def __init__(self, format_options=None):
            captured["format_options"] = format_options

        def convert(self, _path):
            return SimpleNamespace(document=document)

    document_converter.DocumentConverter = FakeConverter
    document_converter.PdfFormatOption = lambda **kwargs: SimpleNamespace(**kwargs)
    for name, module in (
        ("docling", types.ModuleType("docling")),
        ("docling.datamodel", types.ModuleType("docling.datamodel")),
        ("docling.datamodel.base_models", base_models),
        ("docling.datamodel.pipeline_options", pipeline_options),
        ("docling.document_converter", document_converter),
    ):
        monkeypatch.setitem(sys.modules, name, module)
    return captured


def _docling_pdf_ready(monkeypatch, tmp_path):
    """بيئة docling الإلزامية: تحديد صريح للخلفية + نماذج محلية + أوفلاين."""
    monkeypatch.setenv("VEIO_DOCUMENT_BACKEND", "docling")
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    monkeypatch.setenv("DOCLING_ARTIFACTS_PATH", str(artifacts))
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF fixture")
    return pdf


def test_docling_backend_adds_page_count_header(monkeypatch, tmp_path):
    from integrations.luna_docling import DoclingPDFReader

    document = SimpleNamespace(
        pages={number: SimpleNamespace() for number in range(1, 8)},
        export_to_markdown=lambda: "نص المستند",
    )
    captured = _install_fake_docling(monkeypatch, document=document)
    pdf = _docling_pdf_ready(monkeypatch, tmp_path)

    text = DoclingPDFReader.read_pdf(pdf)

    assert text.startswith("[قراءة PDF عبر Docling | صفحات: 7]")
    assert "نص المستند" in text
    assert captured["format_options"]  # خيارات خط الأنابيب مرّت فعليًا


def test_docling_without_page_count_omits_header(monkeypatch, tmp_path):
    from integrations.luna_docling import DoclingPDFReader

    document = SimpleNamespace(export_to_markdown=lambda: "نص المستند")
    _install_fake_docling(monkeypatch, document=document)
    pdf = _docling_pdf_ready(monkeypatch, tmp_path)

    text = DoclingPDFReader.read_pdf(pdf)

    assert not text.startswith("[قراءة PDF")
    assert text == "نص المستند"


# ---------------------------------------------------------------- 3) PPTX
def test_pptx_slides_get_numbered_markers(monkeypatch, tmp_path):
    monkeypatch.setattr(cap, "inspect_office_package", lambda _path: None)

    slide_one = SimpleNamespace(shapes=[
        SimpleNamespace(has_text_frame=True, text="عنوان الشريحة الأولى"),
        SimpleNamespace(has_table=True, rows=[]),
    ])
    slide_two = SimpleNamespace(shapes=[
        SimpleNamespace(has_text_frame=True, text="نقاط الشريحة الثانية"),
    ])

    class FakePresentation:
        def __init__(self, _path):
            self.slides = [slide_one, slide_two]

    monkeypatch.setitem(sys.modules, "pptx", SimpleNamespace(Presentation=FakePresentation))
    deck = tmp_path / "deck.pptx"
    deck.write_bytes(b"PK fixture")

    text = DocumentReader.read(str(deck), ocr_enabled=False)

    assert "[الشريحة 1]" in text and "[الشريحة 2]" in text
    assert text.index("[الشريحة 1]") < text.index("عنوان الشريحة الأولى") < text.index("[الشريحة 2]")


# ---------------------------------------------------------------- 4) XLSX
def test_xlsx_sheets_get_name_markers(monkeypatch, tmp_path):
    monkeypatch.setattr(cap, "inspect_office_package", lambda _path: None)

    class FakeSheet:
        def __init__(self, title, rows):
            self.title = title
            self._rows = rows

        def iter_rows(self, values_only=True):
            return iter(self._rows)

    class FakeWorkbook:
        def __init__(self):
            self.worksheets = [
                FakeSheet("درجات", [("اسم", "درجة"), ("سارة", 95)]),
                FakeSheet("غياب", []),
            ]

        def close(self):
            pass

    def fake_load_workbook(_path, read_only=False, data_only=False):
        return FakeWorkbook()

    monkeypatch.setitem(sys.modules, "openpyxl", SimpleNamespace(load_workbook=fake_load_workbook))
    workbook_file = tmp_path / "book.xlsx"
    workbook_file.write_bytes(b"PK fixture")

    text = DocumentReader.read(str(workbook_file), ocr_enabled=False)

    assert "[ورقة: درجات]" in text and "[ورقة: غياب]" in text
    assert "سارة\t95" in text
    assert text.index("[ورقة: درجات]") < text.index("[ورقة: غياب]")

