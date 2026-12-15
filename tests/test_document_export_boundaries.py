# -*- coding: utf-8 -*-
"""حدود مسارات وحدود محتوى تصدير المستندات (الأنظمة 5 و49).

يثبت أن عنوان محادثة غير موثوق لا يُخرج ملفًا خارج generated_media،
أن اسم ورقة Excel يتبع قواعدها، وأن الاختصار في PowerPoint يُعلَن
ولا يُحذف بصمت، وأن خلايا Excel تبقى نصًا لا صيغًا تنفيذية.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from loky_document_tools import (  # noqa: E402
    MAX_PPTX_BODY_LINES,
    MAX_PPTX_SECTIONS,
    MAX_XLSX_CELL_CHARS,
    _sheet_name,
    _title_slug,
    export_docx,
    export_pptx,
    export_xlsx,
    make_markdown_table,
    parse_markdown_table,
)

TRICKY_TITLES = ["../../..", "..\\..\\تسريب", "a/b\\c:d?e*f[g]", "تقرير | خبيث", "", None]


def _assert_inside_generated_media(path: Path, project_dir: Path):
    assert path.resolve().parent == (project_dir / "generated_media").resolve()
    assert ".." not in path.parts
    assert path.is_file()


@pytest.mark.parametrize("title", TRICKY_TITLES)
def test_untrusted_title_never_escapes_generated_media_in_docx(tmp_path, title):
    _assert_inside_generated_media(export_docx(tmp_path, title, "سطر واحد"), tmp_path)


@pytest.mark.parametrize("title", TRICKY_TITLES)
def test_untrusted_title_never_escapes_generated_media_in_pptx(tmp_path, title):
    _assert_inside_generated_media(export_pptx(tmp_path, title, "سطر واحد"), tmp_path)


@pytest.mark.parametrize("title", TRICKY_TITLES)
def test_untrusted_title_never_escapes_generated_media_in_xlsx(tmp_path, title):
    table = "| أ | ب |\n| --- | --- |\n| 1 | 2 |"
    _assert_inside_generated_media(export_xlsx(tmp_path, title, table), tmp_path)


def test_title_slug_defaults_are_safe_and_bounded():
    assert _title_slug(None) == "LOKY_Reply"
    assert _title_slug("   ") == "LOKY_Reply"
    assert _title_slug("////") == "LOKY_Reply"
    assert 0 < len(_title_slug("عنوان طويل " * 20)) <= 60
    assert _title_slug("تقرير القناة/الدراسة") == "تقرير_القناة_الدراسة"


def test_sheet_name_follows_excel_rules():
    assert _sheet_name(None) == "النتيجة"
    assert len(_sheet_name("ورقة عمل ذات اسم طويل جدًا " * 4)) <= 31
    for banned in ":/\\?*[]":
        assert banned not in _sheet_name("حرف" + banned + "ممنوع")
    assert _sheet_name("History") == "سجل النتيجة"
    assert _sheet_name("'مقتبس'") == "مقتبس"


def test_parse_markdown_table_without_a_table_is_empty():
    assert parse_markdown_table("فقرة عادية بلا جداول") == []
    assert parse_markdown_table("") == []


def test_parse_markdown_table_skips_separator_and_pads_rows():
    content = "| أ | ب |\n| --- | --- |\n| واحد |\n| اثنين | اثنان | ثلاثة |"
    rows = parse_markdown_table(content)
    assert rows[0] == ["أ", "ب"]
    assert rows[1] == ["واحد", ""]
    assert rows[2] == ["اثنين", "اثنان | ثلاثة"]


def test_parse_markdown_table_needs_two_rows_at_least():
    assert parse_markdown_table("| أ | ب |") == []


def test_markdown_table_escapes_pipes_in_cells():
    source = "| أ | ب |\n| --- | --- |\n| قيمة | x | y |"
    parsed = parse_markdown_table(source)
    assert parsed[1] == ["قيمة", "x | y"]
    assert "x \\| y" in make_markdown_table(source)


def test_xlsx_formulas_from_chat_stay_text(tmp_path):
    from openpyxl import load_workbook

    content = "| الحساب | القيمة |\n| --- | --- |\n| مجموع | =1+1 |"
    path = export_xlsx(tmp_path, "حساب", content)
    book = load_workbook(path)
    cell = book.active["B2"]
    book.close()
    assert cell.data_type == "s"
    assert cell.value == "=1+1"


def test_xlsx_cells_are_truncated_to_the_declared_limit(tmp_path):
    from openpyxl import load_workbook

    long_value = "ن" * (MAX_XLSX_CELL_CHARS + 5000)
    content = "| مفتاح | قيمة |\n| --- | --- |\n| نص | " + long_value + " |"
    path = export_xlsx(tmp_path, "طويل", content)
    book = load_workbook(path, read_only=True)
    rows = list(book.active.values)
    book.close()
    assert len(rows[1][1]) == MAX_XLSX_CELL_CHARS


def test_pptx_truncates_extra_sections_with_an_explicit_warning(tmp_path):
    from pptx import Presentation

    content = "\n".join(f"# عنوان {index}\nسطر {index}" for index in range(1, MAX_PPTX_SECTIONS + 6))
    path = export_pptx(tmp_path, "عرض", content)
    deck = Presentation(path)
    texts = [shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame]
    assert len(deck.slides) == MAX_PPTX_SECTIONS + 1
    assert "تنبيه اختصار" in texts
    assert "تم حذف 5 قسمًا" in "\n".join(texts)


def test_pptx_truncates_long_sections_with_an_explicit_warning(tmp_path):
    from pptx import Presentation

    body = "\n".join(f"سطر {index}" for index in range(1, MAX_PPTX_BODY_LINES + 4))
    path = export_pptx(tmp_path, "تقرير", "# التقرير\n" + body)
    deck = Presentation(path)
    texts = [shape.text for slide in deck.slides for shape in slide.shapes if shape.has_text_frame]
    assert len(deck.slides) == 2
    assert "تم حذف 3 سطرًا" in "\n".join(texts)


def test_docx_headings_are_capped_and_bullets_are_kept(tmp_path):
    from docx import Document

    content = "# عنوان أول\n- نقطة أولى\n#### عنوان عميق جدًا\nنص عادي"
    path = export_docx(tmp_path, "تقرير", content)
    doc = Document(path)
    styles_by_text = {p.text: p.style.name for p in doc.paragraphs}
    assert styles_by_text["عنوان أول"] == "Heading 1"
    assert styles_by_text["عنوان عميق جدًا"] == "Heading 3"
    assert styles_by_text["نقطة أولى"] == "List Bullet"
    assert styles_by_text["نص عادي"] not in ("Heading 1", "List Bullet")


def test_docx_renders_link_and_image_tokens_as_plain_text(tmp_path):
    from docx import Document

    content = "راجع [[LOKY_LINK|الدليل|file:///x]] و[[LOKY_IMAGE|file:///y.png]] ثم أكمل"
    path = export_docx(tmp_path, "روابط", content)
    doc = Document(path)
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "الدليل" in text and "LOKY_LINK" not in text
    assert "صورة مرفقة في المحادثة" in text and "LOKY_IMAGE" not in text
