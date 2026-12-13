# -*- coding: utf-8 -*-
"""المرحلة ب — مسار الإدخال الموحد: Word وPowerPoint وExcel تتحول لمصادر مذاكرة كاملة."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402
from loky_media_study_tools import MediaStudyError, MediaStudyTools  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

pytest.importorskip("docx")
pytest.importorskip("pptx")
pytest.importorskip("openpyxl")


def _make_docx(path: Path) -> Path:
    from docx import Document
    doc = Document()
    doc.add_heading("قانون نيوتن الأول", level=1)
    doc.add_paragraph("يبقى الجسم ساكنًا أو متحركًا بسرعة ثابتة ما لم تؤثر عليه قوة محصلة.")
    doc.add_paragraph("يسمى هذا المبدأ مبدأ العطالة.")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "المقدار"
    table.rows[0].cells[1].text = "الرمز"
    doc.save(str(path))
    return path


def _make_pptx(path: Path) -> Path:
    from pptx import Presentation
    from pptx.util import Inches
    prs = Presentation()
    layout = prs.slide_layouts[1]
    slide1 = prs.slides.add_slide(layout)
    slide1.shapes.title.text = "المتاهات الحركية"
    slide1.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = "السرعة متجهة: مقدار واتجاه."
    slide2 = prs.slides.add_slide(layout)
    slide2.shapes.title.text = "قانون نيوتن الثاني"
    slide2.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = "القوة تساوي الكتلة في التسارع."
    prs.save(str(path))
    return path


def _make_xlsx(path: Path) -> Path:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "الأوزان الذرية"
    ws.append(["العنصر", "الوزن"])
    ws.append(["الهيدروجين", 1.008])
    wb.save(str(path))
    return path


def test_docx_becomes_full_study_source(tmp_path):
    docx_path = _make_docx(tmp_path / "lecture.docx")
    text = MediaStudyTools.read_study_document(docx_path)
    assert "قانون نيوتن الأول" in text and "مبدأ العطالة" in text and "المقدار" in text
    assert len(text) >= 20


def test_pptx_keeps_slide_numbers(tmp_path):
    pptx_path = _make_pptx(tmp_path / "slides.pptx")
    text = MediaStudyTools.read_study_document(pptx_path)
    assert "[الشريحة 1]" in text and "[الشريحة 2]" in text
    assert "القوة تساوي الكتلة في التسارع" in text


def test_xlsx_keeps_sheet_names(tmp_path):
    xlsx_path = _make_xlsx(tmp_path / "data.xlsx")
    text = MediaStudyTools.read_study_document(xlsx_path)
    assert "[ورقة: الأوزان الذرية]" in text and "الهيدروجين" in text


def test_txt_passthrough_and_missing_file_error(tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("نص ملاحظات بسيط للمذاكرة.", encoding="utf-8")
    assert "ملاحظات" in MediaStudyTools.read_study_document(txt)
    with pytest.raises(MediaStudyError):
        MediaStudyTools.read_study_document(tmp_path / "ghost.docx")
    bad = tmp_path / "file.exe"
    bad.write_bytes(b"MZ")
    with pytest.raises(MediaStudyError):
        MediaStudyTools.read_study_document(bad)


@pytest.fixture(scope="module")
def worker_ns(tmp_path_factory):
    ns, log = h.load(tmp_path_factory.mktemp("ingest_worker"))
    worker_cls = ns.get("MediaStudyWorker")
    if worker_cls is None or not hasattr(worker_cls, "_ensure_source"):
        pytest.skip("harness لم يستطع تحميل MediaStudyWorker في هذه البيئة")
    return ns


def test_worker_ensure_source_imports_docx_like_pdf(tmp_path, worker_ns):
    docx_path = _make_docx(tmp_path / "lecture.docx")
    suite = StudySuite(tmp_path)
    tools = worker_ns["MEDIA_STUDY"]
    payload = {"name": "lecture.docx", "path": str(docx_path)}
    item = worker_ns["MediaStudyWorker"]._ensure_source(suite, tools, payload)
    assert item["type"] == "docx" and item["path"] == str(docx_path)
    stored = suite.get_source(item["id"])
    assert stored and "مبدأ العطالة" in stored["text"]
    again = worker_ns["MediaStudyWorker"]._ensure_source(suite, tools, dict(payload))
    assert again["id"] == item["id"]
    assert len([x for x in suite.list_sources() if x.get("type") == "docx"]) == 1


def test_e2e_docx_through_worker_summary(tmp_path):
    ns, log = h.load(tmp_path)
    docx_path = _make_docx(tmp_path / "lecture.docx")
    ns["attachments_ref"]()[:] = [{"name": "lecture.docx", "path": str(docx_path), "content": "", "kind": "docx"}]
    consumed = ns["handle_media_study_command"]("لخص الملف المرفق")
    if not consumed:
        pytest.skip("المسار الطرفي غير متاح في هذه البيئة")
    assert ns["STUDY_SUITE"].list_sources(), "يجب أن يتحول ملف Word لمصدر مذاكرة"
    source = ns["STUDY_SUITE"].list_sources()[-1]
    assert source.get("type") == "docx"
    stored = ns["STUDY_SUITE"].get_source(source["id"])
    assert "مبدأ العطالة" in stored["text"]
