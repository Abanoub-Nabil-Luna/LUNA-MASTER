# -*- coding: utf-8 -*-
"""اختبارات سكربت قياس أداء الأرشيف — نظام #49.

تغطي المنطق النقي بلا تشغيل قاعدة حقيقية: حتمية الخطة وأطوالها
المضبوطة وتفرّد المؤشرات، رفض المعاملات الفاسدة، رياضيات الملخص،
تنسيق التقرير، وسلوك run_benchmark مع فهرس مزيف (نجاح وتحذير
content_pending_protection وغياب stats وحد ذاكرة صغير يُظهر تجاوز السقف).

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب) —
أوامر التشغيل على Windows بعد الدمج:
    python -m pytest tests/test_archive_benchmark_s49.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import pytest  # noqa: E402

import benchmark_archive as bench  # noqa: E402


def test_build_plan_is_deterministic_with_exact_lengths():
    first = bench.build_plan(4, 600, seed=11)
    second = bench.build_plan(4, 600, seed=11)
    assert first == second
    assert len(first) == 4
    for name, text in first:
        assert len(text) == 600
        assert name.startswith("bench-doc-") and name.endswith(".txt")
        assert text.split(" ", 1)[0].startswith("مؤشر")


def test_build_plan_probes_are_unique():
    plan = bench.build_plan(8, 400, seed=3)
    probes = [text.split(" ", 1)[0] for _name, text in plan]
    assert len(set(probes)) == 8


def test_build_plan_rejects_invalid_arguments():
    with pytest.raises(bench.BenchmarkConfigError):
        bench.build_plan(0, 600)
    with pytest.raises(bench.BenchmarkConfigError):
        bench.build_plan(3, 50)


def test_summarize_math_and_empty_case():
    summary = bench.summarize([0.1, 0.2, 0.3])
    assert summary == {"count": 3, "total_s": 0.6, "avg_ms": 200.0, "min_ms": 100.0, "max_ms": 300.0}
    assert bench.summarize([]) == {"count": 0}


class FakeIndex:
    """فهرس مزيف يوثق النداءات — بلا SQLite ولا حماية DPAPI."""

    MAX_MEMORY_SEARCH_CHARS = 10_000_000  # لا يعتمد عليه السكربت — يُمرَّر صراحة

    def __init__(self, *, status="ok", with_stats=True):
        self.calls = []
        self._status = status
        if with_stats:
            self.stats = lambda: {"items": len(self.calls)}

    def index_content(self, path, text):
        self.calls.append(str(path))
        return {"status": self._status, "content_chars": len(text)}

    def get_indexed_content(self, path):
        return {"path": str(path)}

    def list_items(self, query=""):
        return [{"query": query}]


def test_run_benchmark_with_fake_index(tmp_path):
    plan = bench.build_plan(3, 500, seed=5)
    index = FakeIndex()
    result = bench.run_benchmark(index, plan, tmp_path, memory_limit=1000, probe_count=2)
    assert result["documents"] == 3 and result["total_chars"] == 1500
    assert result["exceeds_memory_limit"] is True  # 1500 > 1000
    assert result["indexing"]["count"] == 3
    assert result["search"]["count"] == 2 and result["search_hits"] == 2
    assert result["warnings"] == [] and result["stats"] == {"items": 3}
    assert len(index.calls) == 3


def test_run_benchmark_records_pending_protection_as_warning(tmp_path):
    plan = bench.build_plan(2, 300, seed=1)
    index = FakeIndex(status="content_pending_protection")
    result = bench.run_benchmark(index, plan, tmp_path, memory_limit=None, probe_count=1)
    assert len(result["warnings"]) == 2
    assert "content_pending_protection" in result["warnings"][0]


def test_run_benchmark_without_stats_method(tmp_path):
    plan = bench.build_plan(1, 300, seed=2)
    index = FakeIndex(with_stats=False)
    result = bench.run_benchmark(index, plan, tmp_path, memory_limit=None, probe_count=1)
    assert result["stats"] is None


def test_format_report_sections_and_json_serializable(tmp_path):
    import json
    plan = bench.build_plan(2, 300, seed=4)
    result = bench.run_benchmark(FakeIndex(), plan, tmp_path, memory_limit=10_000_000, probe_count=1)
    report = bench.format_report(result)
    assert "قياس أداء الأرشيف الذكي" in report
    assert "الفهرسة" in report and "البحث" in report
    assert "سقف ذاكرة البحث" in report
    json.dumps(result, ensure_ascii=False)  # قابل للتسلسل بلا خطأ
