# -*- coding: utf-8 -*-
"""اختبارات مقارنة إصدارات المستندات — بملفات حقيقية مؤقتة وبلا شبكة."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
for p in (str(ROOT), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from loky_document_diff import (  # noqa: E402
    DocumentDiffError,
    compare_documents,
    format_diff_report,
)


def _txt(tmp_path: Path, name: str, lines: list[str]) -> Path:
    file_path = tmp_path / name
    file_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return file_path


def test_identical_files_report_same(tmp_path):
    first = _txt(tmp_path, "a.txt", ["سطر أول", "سطر ثانٍ"])
    second = _txt(tmp_path, "b.txt", ["سطر أول", "سطر ثانٍ"])
    report = compare_documents(first, second)
    assert report["same"] is True
    assert report["added"] == 0 and report["removed"] == 0
    assert report["changes"] == []
    assert "متطابقان" in format_diff_report(report)


def test_added_and_removed_lines_are_counted_with_previews(tmp_path):
    old = _txt(tmp_path, "old.txt", ["مقدمة", "فقرة قديمة ستُحذف", "خاتمة"])
    new = _txt(tmp_path, "new.txt", ["مقدمة", "فقرة جديدة أُضيفت", "خاتمة", "سطر إضافي"])
    report = compare_documents(old, new)
    assert report["same"] is False
    assert report["added"] == 2
    assert report["removed"] == 1
    texts = [c["text"] for c in report["changes"]]
    assert any("أُضيفت" in t for t in texts)
    assert any("ستُحذف" in t for t in texts)
    assert report["changes_truncated"] is False


def test_previews_are_capped_and_changes_truncated_flag_works(tmp_path):
    old = _txt(tmp_path, "old.txt", [f"نص قديم {i} " + "كلمة " * 60 for i in range(5)])
    new = _txt(tmp_path, "new.txt", [f"نص جديد {i} " + "كلمة " * 60 for i in range(5)])
    report = compare_documents(old, new, max_changes=3)
    assert len(report["changes"]) <= 3
    assert all(len(c["text"]) <= 160 for c in report["changes"])
    assert report["changes_truncated"] is True


def test_same_path_and_missing_files_are_rejected(tmp_path):
    only = _txt(tmp_path, "only.txt", ["سطر"])
    with pytest.raises(DocumentDiffError, match="نفسه"):
        compare_documents(only, only)
    with pytest.raises(DocumentDiffError, match="غير موجود"):
        compare_documents(only, tmp_path / "missing.txt")


def test_docx_pair_compares_extracted_text(tmp_path):
    pytest.importorskip("docx")
    from docx import Document

    old_doc = tmp_path / "old.docx"
    new_doc = tmp_path / "new.docx"
    doc = Document()
    doc.add_paragraph("مقدمة التقرير")
    doc.add_paragraph("النتيجة الأولى: 42")
    doc.save(old_doc)
    doc2 = Document()
    doc2.add_paragraph("مقدمة التقرير")
    doc2.add_paragraph("النتيجة الأولى: 43")
    doc2.add_paragraph("توصية جديدة")
    doc2.save(new_doc)

    report = compare_documents(old_doc, new_doc)
    assert report["same"] is False
    assert report["added"] == 2
    assert report["removed"] == 1
    assert any("43" in c["text"] for c in report["changes"])


def test_report_format_lists_changes_and_honest_note(tmp_path):
    old = _txt(tmp_path, "old.txt", ["أ"])
    new = _txt(tmp_path, "new.txt", ["أ", "ب"])
    report = compare_documents(old, new)
    text = format_diff_report(report)
    assert "مقارنة" in text and "➕" in text
    assert "التنسيق البصري" in text


def test_main_wires_the_chat_command():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from loky_document_diff import compare_documents, format_diff_report, DocumentDiffError" in main_source
    assert "LOK.audit('document_diff'" in main_source
