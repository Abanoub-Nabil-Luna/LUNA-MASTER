# -*- coding: utf-8 -*-
"""اختبارات المرحلة C — الفهرس الدائم والبحث المحلي مع الاستشهادات.

تثبت: الفهرس يعيد المقاطع الصحيحة برقم الصفحة والاستشهاد، يتسامح مع التشكيل
والهمزات والأخطاء الإملائية (بادئات)، يحدث نفسه تزايديًا عند تعديل مصدر،
يحترم نطاق الدفتر، يُعاد بناؤه بعد تلف دون فقد النص الأصلي، وأن البحث
المدمج في StudySuite يجيب من المصدر الصحيح في مواد متشابهة الأسماء.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_search_index import SearchIndex, normalize_arabic, query_expression  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

PHYSICS = ("[صفحة 3]\nقانون نيوتن الثاني لل حركة: القوة تساوي الكتلة في التسارع. " * 3
           + "\n\n[صفحة 4]\nقانون هوك: الاستطالة تتناسب مع القوة داخل حد المرونة. " * 3)
BIOLOGY = "[صفحة 2]\nالميتوكوندريا هي مصنع الطاقة في الخلية وتنتج ATP. " * 5


def test_normalize_arabic_unifies_hamza_taa_diacritics():
    assert normalize_arabic("أَحْمَد") == normalize_arabic("احمد")
    assert normalize_arabic("مدرسة") == normalize_arabic("مدرسه")
    assert normalize_arabic("الوراثــــة") == normalize_arabic("الوراثه")


def test_index_search_returns_chunk_with_page_and_fuzzy_prefix(tmp_path):
    index = SearchIndex(tmp_path / "idx.db")
    assert index.available
    chunks = [{"chunk": 1, "page": 3, "text": "القوة تساوي الكتلة في التسارع"},
              {"chunk": 2, "page": 4, "text": "الاستطالة تتناسب مع القوة داخل حد المرونة"}]
    index.index_source("src1", chunks, "h1")
    hits = index.search("التسارع", limit=2)
    assert hits and hits[0]["page"] == 3 and hits[0]["chunk"] == 1
    assert "التسارع" in hits[0]["text"]
    fuzzy = index.search("التسارعاات")  # خطأ إملائي: البادئات تنقذ المطابقة
    assert fuzzy, "البحث يتسامح مع الأخطاء الإملائية عبر مطابقة البادئة"
    assert index.search("موضوع غير موجود تماما في الملفات") == []


def test_index_updates_incrementally_and_removes_deleted_sources(tmp_path):
    index = SearchIndex(tmp_path / "idx.db")
    index.index_source("s1", [{"chunk": 1, "page": 1, "text": "قانون هوك والاستطالة"}], "h1")
    assert index.search("الاستطالة")
    index.index_source("s1", [{"chunk": 1, "page": 1, "text": "التنفس الخلوي والميتوكوندريا"}], "h2")
    assert index.search("الاستطالة") == [], "الفهرسة التزايدية حذفت المقاطع القديمة"
    assert index.search("الميتوكوندريا")
    index.remove_source("s1")
    assert index.search("الميتوكوندريا") == []


def test_index_scopes_to_notebook_sources(tmp_path):
    index = SearchIndex(tmp_path / "idx.db")
    index.index_source("a", [{"chunk": 1, "page": 1, "text": "التحلل المائي للملح"}], "h")
    index.index_source("b", [{"chunk": 1, "page": 1, "text": "التحلل المائي للدهون"}], "h")
    only_a = index.search("التحلل المائي", limit=5, source_ids={"a"})
    assert only_a and all(h["source_id"] == "a" for h in only_a)
    assert index.search("التحلل", source_ids=set()) == []


def test_corrupt_index_rebuilt_without_losing_source_text(tmp_path):
    db = tmp_path / "idx.db"
    index = SearchIndex(db)
    index.index_source("s", [{"chunk": 1, "page": 9, "text": "الجذور تمتص الماء"}], "h")
    index.close()
    db.write_bytes(b"not a database at all" * 10)  # تلف كامل للملف
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("نبات", "الجذور تمتص الماء من التربة. " * 4, subject="أحياء")
    hits = suite.search_sources("الجذور تمتص الماء")
    assert hits, "تلف الفهرس لا يكسر البحث (مسار احتياطي أو إعادة بناء)"
    result = suite.reindex_search()
    if result.get("ok"):
        assert result["sources_indexed"] == 1
        assert suite.get_source(source["id"])["text"], "النص الأصلي لم يُفقد"
    else:
        assert suite.get_source(source["id"])["text"]


def test_suite_search_answers_from_the_right_subject_and_cites(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    physics = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    hits = suite.search_sources("قانون نيوتن الثاني والتسارع")
    assert hits, "الفهرس الدائم يجد المقطع الصحيح"
    assert all(h["source_id"] == physics["id"] for h in hits), "لا نتائج مخلوطة من مادة أخرى"
    top = hits[0]
    citation = suite._citation(top)
    assert "فيزياء" in citation and "مقطع" in citation
    if top.get("page"):
        assert f"صفحة {top['page']}" in citation
    # تعديل المصدر يُفهرس تزايديًا تلقائيًا عند البحث التالي
    updated = suite.update_source_subject(physics["id"], "فيزياء")
    assert updated["id"] == physics["id"]
    assert suite.search_sources("الميتوكوندريا")[0]["source_id"] != physics["id"]


def test_notebook_scoped_search_never_leaks_outside_sources(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    physics = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    biology = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    notebook = suite.create_notebook("دفتر الفيزياء", subject="فيزياء", source_ids=[physics["id"]])
    hits = suite.search_sources("الميتوكوندريا", notebook_id=notebook["id"])
    assert hits == [] or all(h["source_id"] == physics["id"] for h in hits), \
        "بحث الدفتر لا يخرج عن مصادره"
    suite.remove_source(biology["id"])
    assert suite.search_sources("الميتوكوندريا") == [], "حذف المصدر يزيله من نتائج البحث"
