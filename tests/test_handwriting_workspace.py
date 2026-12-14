# -*- coding: utf-8 -*-
"""اختبارات مساحة الكتابة اليدوية (المواصفة: كتابة يدوية مع OCR اختياري وتحويلها لمحتوى قابل للبحث).

كل شيء عبر StudySuite وموجّه الأوامر الحقيقيين — بلا Mock. OCR غير متاح في بيئة
الاختبار، فيُختبر الرفض الصادق له، ومسار النص اليدوي (بديل المشروع الموثق)،
وأن الصفحات بلا نص لا تظهر في البحث أبدًا.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite, StudySuiteError  # noqa: E402


def _image(tmp_path, name="صفحة1.png"):
    from PIL import Image
    path = tmp_path / name
    Image.new("RGB", (120, 60), "white").save(path)
    return path


def test_save_refuses_missing_or_non_image_paths(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(StudySuiteError):
        suite.save_handwriting_page("")
    with pytest.raises(StudySuiteError):
        suite.save_handwriting_page(str(tmp_path / "مش-موجود.png"))
    text_file = tmp_path / "ملاحظات.txt"
    text_file.write_text("نص", encoding="utf-8")
    with pytest.raises(StudySuiteError):
        suite.save_handwriting_page(str(text_file))
    assert suite.list_handwriting_pages() == [], "الرفض لا يحفظ شيئًا"


def test_save_without_ocr_stays_pending_and_out_of_search(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = _image(tmp_path)
    page = suite.save_handwriting_page(str(path), ocr_enabled=False)
    assert page["status"] == "pending_ocr" and page["text"] == ""
    assert page["image_name"] == path.name
    assert suite.list_handwriting_pages()[0]["id"] == page["id"]
    assert suite.search_handwriting("أي كلمة") == [], "صفحة بلا نص لا تظهر في البحث"
    overview = suite.handwriting_pages_overview()
    assert "بانتظار OCR" in overview and "مش هتظهر في البحث" in overview or "لن تظهر في البحث" in overview


def test_ocr_failure_refused_honestly_with_alternatives(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = _image(tmp_path, "خط.png")
    with pytest.raises(StudySuiteError) as exc:
        suite.save_handwriting_page(str(path))
    message = str(exc.value)
    assert "OCR" in message, "الرفض يوضح أن السبب OCR"
    assert "Tesseract" in message and "يدويًا" in message, "الرفض يذكر البديلين الموثقين"
    assert suite.list_handwriting_pages() == [], "فشل OCR لا يحفظ صفحة نصية وهمية"


def test_manual_text_page_is_indexed_and_searchable(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    path = _image(tmp_path)
    page = suite.save_handwriting_page(str(path), title="قوانين الوحدة",
                                       text="قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع",
                                       ocr_enabled=False)
    assert page["status"] == "indexed" and page["ocr"] == "manual"
    hits = suite.search_handwriting("نيوتن")
    assert hits and "قوانين الوحدة" in hits[0]["name"]
    assert "تساوي" in hits[0]["excerpt"]
    assert suite.search_handwriting("البناء الضوئي") == [], "كلمة غير موجودة بلا نتيجة"
    reloaded = StudySuite(tmp_path, llm=None)
    assert [p["id"] for p in reloaded.list_handwriting_pages()] == [page["id"]]
    assert reloaded.search_handwriting("نيوتن"), "الفهرسة الدائمة تعمل بعد إعادة التحميل"


def test_router_round_trip(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    path = _image(tmp_path)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("صفحات الكتابة اليدوية")
    assert log["launched"][-1][0] == "handwriting_list" and not log["errors"]
    assert "مفيش صفحات محفوظة" in str(log["results"][-1][1])

    suite.save_handwriting_page(str(path), title="مقدمة",
                                text="النواة تخزن المادة الوراثية في الخلية",
                                ocr_enabled=False)
    assert run("صفحات الكتابة اليدوية")
    assert "مقدمة" in str(log["results"][-1][1])

    assert run("ابحث في كتاباتي: النواة")
    assert log["launched"][-1][0] == "handwriting_search" and not log["errors"]
    result = str(log["results"][-1][1])
    assert "1 نتيجة" in result and "مقدمة" in result, result

    assert run("ابحث في كتاباتي: الكلوروفيل")
    assert "مفيش نتيجة" in str(log["results"][-1][1]), "بحث بلا نتيجة رفض صادق"


def test_router_save_attempts_ocr_and_refuses_honestly(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    path = _image(tmp_path, "صورتين.png")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run(f"الكتابة اليدوية: {path}")
    assert log["launched"][-1][0] == "handwriting_save"
    assert log["errors"], "OCR غير متاح هنا — رفض صادق بدل نتيجة وهمية"
    assert "OCR" in str(log["errors"][-1][1])
    assert ns["STUDY_SUITE"].list_handwriting_pages() == [], "الفشل لا يحفظ صفحة"

    missing = tmp_path / "غير-موجود.png"
    assert run(f"الكتابة اليدوية: {missing}")
    assert log["errors"] and "مش موجود" in str(log["errors"][-1][1])
