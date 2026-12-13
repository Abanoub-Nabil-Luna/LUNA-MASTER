# -*- coding: utf-8 -*-
"""اختبارات المقاييس المعيارية لمحركات الدراسة (قسم 15: الاختيار بالقياس).

القياس على المحركات الحقيقية (BKT في study_bkt_engine والفهرس الهجين FTS5)
— بلا Mock — وبعشوائية مثبتة البذرة فالنتائج قابلة للتكرار.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from study_benchmarks import bkt_benchmark, search_benchmark  # noqa: E402


def test_bkt_benchmark_discriminates_known_abilities():
    out = bkt_benchmark()
    means = out["group_means"]
    assert means["قوي"] > 0.70, "طالب قوي (0.90 حقيقي) يجب أن يقترب تقديره من الحقيقة"
    assert means["ضعيف"] < 0.50, "طالب ضعيف (0.25 حقيقي) يجب ألا يُقدَّر عاليًا"
    assert out["strong_weak_gap"] >= 0.30, "المحرك يجب أن يميز بين القوي والضعيف"
    assert 0.0 <= out["calibration_mae"] <= 0.30, "معايرة التقدير على قدر معقول"
    assert out["short_history_refused"] is True, "سجل أقصر من الحد الأدنى يُرفض بصدق لا يُقدَّر"
    assert out["min_evidence"] >= 2


def test_bkt_benchmark_is_deterministic_for_same_seed():
    assert bkt_benchmark() == bkt_benchmark()
    other = bkt_benchmark(seed=7)
    assert other["seed"] == 7 and other["group_means"] != bkt_benchmark(seed=11)["group_means"]


def test_search_benchmark_quality_on_real_hybrid_index(tmp_path):
    out = search_benchmark(tmp_path / "bench.db")
    assert out["docs"] == out["queries"] and out["docs"] >= 10
    assert out["recall_at_5"] >= 0.85, f"Recall@5 منخفض: {out}"
    assert out["mrr"] >= 0.70, f"MRR منخفض: {out}"
    assert out["latency_ms_avg"] is not None and out["latency_ms_avg"] >= 0
    assert out["latency_ms_max"] >= out["latency_ms_avg"]


def test_search_benchmark_rejects_when_index_unavailable(tmp_path, monkeypatch):
    import loky_search_index as mod

    def unavailable_init(self, db_path):
        self.available = False
        self.last_error = "لأغراض الاختبار"

    monkeypatch.setattr(mod.SearchIndex, "__init__", unavailable_init)
    with pytest.raises(RuntimeError):
        search_benchmark(tmp_path / "bench.db")


def test_benchmarks_route_to_real_modes(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("قِس محرك الإتقان")
    assert log["launched"][-1][0] == "bench_mastery" and not log["errors"]
    mastery_text = str(log["results"][-1][1])
    assert "محرك الإتقان" in mastery_text and "المعايرة" in mastery_text

    assert run("قِس جودة البحث")
    assert log["launched"][-1][0] == "bench_search" and not log["errors"]
    search_text = str(log["results"][-1][1])
    assert "Recall@5" in search_text and "MRR" in search_text
