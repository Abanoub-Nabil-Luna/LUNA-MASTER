# -*- coding: utf-8 -*-
"""اختبارات LOKY-138 — مختبر قياس الذكاء والأداء."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_capability_benchmark as lcb  # noqa: E402


def make_bench():
    b = lcb.CapabilityBenchmark()
    b.register(lcb.BenchTask("t1", "اجمع 2+2", "رياضيات", lambda out: 1.0 if out == "4" else 0.0))
    b.register(lcb.BenchTask("t2", "لخص نصًا", "تلخيص", lambda out: min(len(str(out)) / 100, 1.0)))
    b.register(lcb.BenchTask("t3", "ترجم", "ترجمة", lambda out: 1.0 if "hello" in str(out) else 0.0))
    return b


def test_feature_identity():
    assert "LOKY-138" in (lcb.__doc__ or "")


def test_run_scores_and_capabilities():
    b = make_bench()
    ex = lambda prompt, cap: "4" if "2+2" in prompt else "hello"  # noqa: E731
    r = b.run(ex)
    assert r.scores["t1"] == 1.0 and r.scores["t3"] == 1.0
    assert r.by_capability["رياضيات"] == 1.0
    assert r.failed_tasks == [] and r.total_average > 0


def test_out_of_range_score_is_failure():
    b = lcb.CapabilityBenchmark()
    b.register(lcb.BenchTask("bad", "س", "قدرة", lambda out: 5.0))
    r = b.run(lambda p, c: "x")
    assert r.failed_tasks == ["bad"] and r.scores == {}


def test_executor_failure_documented():
    b = make_bench()
    def ex(prompt, cap):
        if "ترجم" in prompt:
            raise RuntimeError("انفجر")
        return "4"
    r = b.run(ex)
    assert "t3" in r.failed_tasks and "t3" not in r.scores
    assert r.scores.get("t1") == 1.0


def test_unknown_task_documented():
    b = make_bench()
    r = b.run(lambda p, c: "x", task_ids=["شبح"])
    assert r.failed_tasks == ["شبح"]


def test_baseline_compare_detects_regression():
    b = make_bench()
    ex_good = lambda p, c: "4" if "2+2" in p else "hello world نص طويل كافي للتلخيص الكامل هنا"  # noqa: E731
    good = b.run(ex_good)
    b.save_baseline(good)
    ex_bad = lambda p, c: "خطأ"  # noqa: E731
    bad = b.run(ex_bad)
    cmp = b.compare_to_baseline(bad)
    assert cmp["verdict"] == "regressed" and cmp["regressions"]


def test_compare_without_baseline_raises():
    b = make_bench()
    try:
        b.compare_to_baseline(b.run(lambda p, c: "x"))
        assert False
    except ValueError:
        pass


def test_duplicate_task_rejected():
    b = make_bench()
    try:
        b.register(lcb.BenchTask("t1", "مكرر", "قدرة", lambda o: 1.0))
        assert False
    except ValueError:
        pass
