# -*- coding: utf-8 -*-
"""قياسات الحجم الواقعي (الخطوة 5: قياسات على بيانات موسعة — الاختيار بالقياس).

نفس محركات المقاييس الحقيقية على نطاق أكبر: BKT على 600 طالب محاكاة بتاريخ أطول،
البحث الهجين على مدقق 30 مستندًا، واللقطة الموحدة على بيانات دراسة فعلية
(مصادر + اختبارات + بطاقات) بقياس زمن وحجم. حدود الجودة حدود انحدار، والقيم
المطبوعة في التقرير من هذه الاختبارات نفسها.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402
from study_benchmarks import bkt_benchmark, search_benchmark  # noqa: E402

SCALE_TEXT = ("{topic} موضوع أساسي في المنهج. المفهوم المحوري هنا هو {concept} ويُشرح "
              "بالتفصيل مع أمثلة تطبيقية وحل تدريجي للتمارين. جوانب الموضوع تشمل "
              "التعريف والخصائص والتطبيقات والأخطاء الشائعة لدى الطلاب عند الامتحانات. ")


def test_bkt_accuracy_at_scale(tmp_path=None):
    report = bkt_benchmark(students_per_group=200, history_len=20)
    assert report["students_per_group"] == 200, "لكل مجموعة 200 طالب (600 إجمالًا)"
    means = report["group_means"]
    assert means["قوي"] > 0.75 and means["ضعيف"] < 0.55, "فصل حقيقي بين المجموعات"
    assert report["strong_weak_gap"] > 0.15, "فجوة القوي/الضعيف ملموسة"
    assert report["calibration_mae"] < 0.25, "معايرة التقدير ضمن أرضية انحدار معقولة لتاريخ 20 إجابة"
    assert report["short_history_refused"] is True, "الرفض الصادق ثابت حتى بالحجم الكبير"
    print(f"BKT_SCALE: {report}")


def test_search_quality_at_scale(tmp_path):
    report = search_benchmark(tmp_path / "bench_scale.db", doc_count=30)
    assert report["docs"] == 30 and report["queries"] == 30
    assert report["recall_at_5"] >= 0.85, f"Recall@5 لا ينهار مع الحجم: {report}"
    assert report["mrr"] >= 0.70, f"MRR مقبول مع 29 مشتتًا: {report}"
    assert report["latency_ms_avg"] < 50, f"زمن الاستجابة يبقى عمليًا: {report}"
    print(f"SEARCH_SCALE: {report}")


def test_unified_snapshot_on_realistic_dataset(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    topics = ["الديناميكا", "الكهربية الساكنة", "الجبر الخطي", "التفاضل", "الإحصاء",
              "الكيمياء العضوية", "علم الوراثة", "الجغرافيا الطبيعية", "الترجمة", "المنطق", "الميكانيكا الكمية", "الكهرومغناطيسية",
              "الهندسة التحليلية", "النحو", "البلاغة", "علم النفس", "الفلسفة", "الرياضة الصحية"]
    for i, topic in enumerate(topics):
        text = " ".join(SCALE_TEXT.format(topic=topic, concept=f"مفهوم{topic}{j}")
                        for j in range(8))
        src = suite.import_source(f"مادة {i + 1}", text, subject=topic)
        suite.generate_quiz(src["id"], count=6)
        suite.generate_flashcards(src["id"], count=18)
    rows_before = {name: suite._rows(name) for name in suite.paths}
    total_rows = sum(len(r) for r in rows_before.values())
    assert total_rows >= 180, f"بيانات واقعية بالحجم: {total_rows} صف"

    summary = suite.create_unified_snapshot()
    assert summary["files"] == len(suite.paths) and summary["rows"] == total_rows
    kb = summary["size_bytes"] / 1024
    assert kb < 2048, f"اللقطة اقتصادية الحجم: {kb:.0f} كيلوبايت لـ{total_rows} صف"
    assert suite.verify_unified_snapshot(summary["path"])["ok"] is True

    reloaded = StudySuite(tmp_path, llm=None)
    out = reloaded.restore_unified_snapshot(summary["path"])
    assert out["restored_files"] == len(suite.paths)
    for name, rows in rows_before.items():
        assert reloaded._rows(name) == rows, f"الاستعادة كاملة ومطابقة: {name}"
    print(f"SNAPSHOT_SCALE: rows={total_rows} files={summary['files']} "
          f"size_kb={kb:.0f} create_ms={summary['elapsed_ms']} restore_ms={out['elapsed_ms']}")
