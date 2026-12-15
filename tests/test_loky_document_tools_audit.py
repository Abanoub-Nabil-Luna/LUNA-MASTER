# -*- coding: utf-8 -*-
"""المرحلة 12 — تدقيق PPTX/XLSX/شرائح/أسماء أوراق في loky_document_tools."""
from __future__ import annotations

from pathlib import Path

import pytest

from modules.core.features.loky_document_tools import (
    _sheet_name,
    _title_slug,
    export_pptx,
    export_xlsx,
    make_markdown_table,
    parse_markdown_table,
)


def test_sheet_name_is_excel_valid_and_derived_from_title():
    # ≤31 حرفًا دائمًا
    assert len(_sheet_name("تقرير مبيعات الربع الرابع لعام 2026 الكامل")) <= 31
    # الأحرف الممنوعة تُستبدل
    for forbidden in (":", "/", "\\", "?", "*", "[", "]"):
        assert forbidden not in _sheet_name(f"تقرير{forbidden}مبيعات")
    # بلا فاصلة عليا طرفية، واسم محجوز يُستبدل
    assert not _sheet_name("'ملخص'").startswith("'")
    assert _sheet_name("History").casefold() != "history"
    # فراغ يعود لاسم افتراضي عربي
    assert _sheet_name("") == "النتيجة"
    assert _sheet_name("???") == "النتيجة"


def test_title_slug_strips_path_and_separator_characters():
    slug = _title_slug("تقرير/مبيعات: الربع 2026")
    assert "/" not in slug and ":" not in slug
    assert _title_slug("") == "LOKY_Reply"


def test_parse_markdown_table_extracts_first_table_only():
    content = "مقدمة\n\n| الاسم | القيمة |\n| --- | --- |\n| أ | 1 |\n| ب | 2 |\n\n| ثانية | |\n| --- | |\n"
    rows = parse_markdown_table(content)
    assert rows[0] == ["الاسم", "القيمة"]
    assert rows[1] == ["أ", "1"]
    assert rows[2] == ["ب", "2"]
    assert len(rows) == 3
    assert parse_markdown_table("لا يوجد جدول هنا") == []


def test_make_markdown_table_escapes_pipes_in_cells():
    table = make_markdown_table("| الملاحظة |\n| --- |\n| نص | يحتوي فاصلًا |")
    lines = table.splitlines()
    assert lines[0] == "| الملاحظة |"
    # الفاصل داخل الخلية مهرب فلن يكسر الجدول
    assert "\\|" in lines[2]


def test_export_xlsx_sheet_name_comes_from_title(tmp_path):
    pytest.importorskip("openpyxl")
    target = export_xlsx(tmp_path, "تقرير مبيعات الربع الرابع لعام 2026", "| البند | القيمة |\n| --- | --- |\n| إجمالي | 100 |")
    from openpyxl import load_workbook
    wb = load_workbook(target, read_only=True)
    try:
        assert len(wb.sheetnames) == 1
        assert wb.sheetnames[0].startswith("تقرير مبيعات")
        assert len(wb.sheetnames[0]) <= 31
        assert wb.properties.title.startswith("تقرير مبيعات")
    finally:
        wb.close()


def test_export_xlsx_writes_formula_like_chat_text_as_literal(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import load_workbook

    formula_like_text = '=HYPERLINK("https://example.invalid","open")'
    target = export_xlsx(
        tmp_path,
        "رد المحادثة",
        f"| النوع | المحتوى |\n| --- | --- |\n| نص | {formula_like_text} |",
    )
    workbook = load_workbook(target, data_only=False)
    try:
        exported = workbook.active["B2"]
        assert exported.value == formula_like_text
        assert exported.data_type == "s"
    finally:
        workbook.close()


def test_chat_office_export_xlsx_keeps_formula_like_text_literal(tmp_path):
    pytest.importorskip("openpyxl")
    from openpyxl import load_workbook
    from modules.core.features.loky_extras import export_office

    formula_like_text = '=HYPERLINK("https://example.invalid","open")'
    markdown = (
        "# تقرير المحادثة\n"
        "| النوع | المحتوى |\n"
        "| --- | --- |\n"
        f"| نص | {formula_like_text} |\n"
        "| عدد | 42 |"
    )
    target = export_office(tmp_path, "xlsx", "تقرير المحادثة", markdown)
    workbook = load_workbook(target, data_only=False)
    try:
        sheet = workbook.active
        assert sheet["B2"].value == formula_like_text
        assert sheet["B2"].data_type == "s"
        # Plain numeric columns remain numeric; only strings are forced to text.
        assert sheet["B3"].value == 42
        assert sheet["B3"].data_type == "n"
    finally:
        workbook.close()


def test_export_xlsx_falls_back_to_default_sheet_name(tmp_path):
    pytest.importorskip("openpyxl")
    target = export_xlsx(tmp_path, "", "نص حر بلا جدول")
    from openpyxl import load_workbook
    wb = load_workbook(target, read_only=True)
    try:
        assert wb.sheetnames[0] == "النتيجة"
    finally:
        wb.close()


def test_export_pptx_adds_truncation_notice_for_overflow(tmp_path):
    pytest.importorskip("pptx")
    content = "\n".join(f"# قسم {i}\nسطر {i}" for i in range(1, 26))
    target = export_pptx(tmp_path, "عرض كبير", content)
    from pptx import Presentation
    prs = Presentation(str(target))
    # 20 شريحة محتوى + شريحة تنبيه اختصار واحدة
    assert len(prs.slides) == 21
    last = prs.slides[-1]
    texts = []
    for shape in last.shapes:
        if shape.has_text_frame:
            texts.append(shape.text_frame.text)
    joined = "\n".join(texts)
    assert "تنبيه اختصار" in joined
    assert "5 قسمًا" in joined


def test_export_pptx_without_overflow_has_no_notice_slide(tmp_path):
    pytest.importorskip("pptx")
    content = "# أولاً\nسطر واحد\n# ثانياً\nسطران"
    target = export_pptx(tmp_path, "عرض صغير", content)
    from pptx import Presentation
    prs = Presentation(str(target))
    assert len(prs.slides) == 2
    assert prs.core_properties.title == "عرض صغير"
