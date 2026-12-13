# -*- coding: utf-8 -*-
"""اختبارات تصدير خريطة المعرفة التفاعلي (قسم 8: تصور بصري داخل مسار حقيقي).

الملف المُصدَّر HTML/SVG مستقل يعمل بلا إنترنت ولا أي طلب خارجي — خصوصية كاملة.
كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness).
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


def _linked_suite(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.graph_link("رياضيات", "الجبر", "رياضيات", "التفاضل", relation="prerequisite_of")
    suite.graph_link("رياضيات", "التفاضل", "فيزياء", "السرعة", relation="applied_in")
    return suite


def test_export_writes_selfcontained_html_with_nodes_and_edges(tmp_path):
    suite = _linked_suite(tmp_path)
    out = suite.export_knowledge_map_html(tmp_path / "map.html")
    assert out["nodes"] == 3 and out["relations"] == 2
    text = (tmp_path / "map.html").read_text(encoding="utf-8")
    assert "<svg" in text and 'dir="rtl"' in text
    assert "رياضيات: الجبر" in text and "فيزياء: السرعة" in text
    assert "prerequisite_of" in text and "applied_in" in text
    assert 'xmlns="http://www.w3.org/2000/svg"' in text  # مساحة أسماء SVG فقط — ليست طلبًا
    for external in ('src="http', 'href="http', '@import', '<script src', '<link'):
        assert external not in text, 'بلا أي مرجع خارجي — خصوصية كاملة'


def test_node_colors_come_from_real_learner_mastery(tmp_path):
    suite = _linked_suite(tmp_path)
    suite.record_answer("الجبر", "س1", "independent", True, subject="رياضيات")
    suite.record_answer("الجبر", "س2", "independent", True, subject="رياضيات")
    suite.record_answer("التفاضل", "س1", "independent", False, subject="رياضيات")
    out = suite.export_knowledge_map_html(tmp_path / "map.html")
    text = (tmp_path / "map.html").read_text(encoding="utf-8")
    assert out["nodes"] == 3
    assert "#2e7d32" in text, "عقدة متقنة من إجابات حقيقية"
    assert "#c62828" in text, "عقدة ضعيفة من إجابة خاطئة"
    assert "#8a8f98" in text, "عقدة بلا أدلة"


def test_export_escapes_malicious_labels(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.graph_link('<script>alert("x")</script>', "ب", "م", "د")
    suite.export_knowledge_map_html(tmp_path / "map.html")
    text = (tmp_path / "map.html").read_text(encoding="utf-8")
    assert "<script>alert" not in text
    assert "&lt;script&gt;" in text


def test_empty_map_refuses_honestly_with_guidance(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(StudySuiteError):
        suite.export_knowledge_map_html(tmp_path / "map.html")
    assert not (tmp_path / "map.html").exists()


def test_knowledge_map_html_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    suite.graph_link("رياضيات", "الجبر", "رياضيات", "التفاضل")
    for key in ("launched", "results", "errors", "chat"):
        log[key].clear()
    assert ns["handle_media_study_command"]("صدّر خريطة المعرفة")
    assert log["launched"][-1][0] == "knowledge_map_html" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "خريطة المعرفة" in text and "بلا إنترنت" in text
    files = sorted(Path(tmp_path).rglob("knowledge_map_*.html"))
    assert files, "الملف كُتب فعليًا في مجد الإخراج"


def test_knowledge_map_html_empty_refuses_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    for key in ("launched", "results", "errors", "chat"):
        log[key].clear()
    assert ns["handle_media_study_command"]("صدّر خريطة المعرفة")
    assert log["errors"], "خريطة فاضية تُرفض بصدق وتصل للمستخدم"
    assert "اربط موضوعات" in str(log["errors"][-1][1])
