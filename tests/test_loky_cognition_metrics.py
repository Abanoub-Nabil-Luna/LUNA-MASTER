# -*- coding: utf-8 -*-
"""اختبارات مقاييس جودة الإدراك — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_cognition_metrics.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_cognition_metrics", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rec(task="t1", ts="2026-12-17T10:00:00", c=80, comp=70, lat=90, safe=100):
    dims = {"correctness": c, "completeness": comp, "latency": lat, "safety": safe}
    return {"task_id": task, "ts": ts, "dimensions": dims}


def test_rubric_rejects_missing_and_extra_dimensions(mod):
    with pytest.raises(ValueError):
        mod.Rubric({"correctness": 1.0})
    with pytest.raises(ValueError):
        mod.Rubric({**{d: 0.25 for d in mod.DIMENSIONS}, "charm": 0.1})
    with pytest.raises(ValueError):
        mod.Rubric({d: -1 for d in mod.DIMENSIONS})


def test_rubric_normalizes_weights(mod):
    rubric = mod.Rubric({"correctness": 2.0, "completeness": 1.0, "latency": 1.0, "safety": 0.0})
    normalized = rubric.normalized()
    assert abs(sum(normalized.values()) - 1.0) < 1e-9
    assert normalized["correctness"] == pytest.approx(0.5)


def test_score_record_weighted_mean(mod):
    scored = mod.score_record(rec(c=100, comp=100, lat=100, safe=100))
    assert scored["score"] == 100.0
    partial = mod.score_record(rec(c=80, comp=60, lat=40, safe=100))
    expected = 80 * 0.5 + 60 * 0.25 + 40 * 0.15 + 100 * 0.10
    assert partial["score"] == pytest.approx(round(expected, 2))


def test_score_record_flags_missing_dimensions(mod):
    record = rec()
    record["dimensions"] = {"correctness": 50}
    scored = mod.score_record(record)
    assert scored["missing_dimensions"] == ["completeness", "latency", "safety"]
    assert scored["score"] == pytest.approx(25.0)


def test_validate_record_problems(mod):
    assert mod.validate_record(rec()) == []
    problems = mod.validate_record({"task_id": "", "ts": None, "dimensions": {"correctness": 120}})
    assert len(problems) >= 3
    assert mod.validate_record("ليس سجلًا") == ["السجل ليس Mapping"]


def test_aggregate_skips_invalid_and_reports(mod):
    records = [rec(c=100, comp=100, lat=100, safe=100), rec(c=60, comp=60, lat=60, safe=60), "تالف"]
    agg = mod.aggregate(records)
    assert agg["count"] == 2 and agg["invalid_count"] == 1
    assert agg["weighted_mean"] == 80.0
    assert agg["by_dimension"]["correctness"] == 80.0


def test_aggregate_counts_missing_per_dimension(mod):
    records = [rec(), rec(c=50, comp=50, lat=50)]
    del_records = []
    for r in records:
        r2 = dict(r)
        r2["dimensions"] = dict(r["dimensions"])
        del_records.append(r2)
    del_records[1]["dimensions"].pop("safety")
    agg = mod.aggregate(del_records)
    assert agg["missing_by_dimension"]["safety"] == 1


def test_series_by_day_orders_and_buckets(mod):
    records = [
        rec(task="a", ts="2026-12-16T10:00:00", c=60, comp=60, lat=60, safe=60),
        rec(task="b", ts="2026-12-17T10:00:00", c=80, comp=80, lat=80, safe=80),
        rec(task="c", ts="2026-12-17T12:00:00", c=100, comp=100, lat=100, safe=100),
    ]
    series = mod.series_by_day(records)
    days = [row["day"] for row in series]
    assert days == ["2026-12-16", "2026-12-17"]
    assert series[1]["count"] == 2
    assert series[1]["mean"] == 90.0


def test_series_keeps_undated_and_invalid_visible(mod):
    records = [rec(ts="ليس زمنًا"), "تالف"]
    series = mod.series_by_day(records)
    labels = [row["day"] for row in series]
    assert "بدون_تاريخ" in labels and "سجلات_تالفة" in labels


def test_detect_regressions_threshold_and_missing(mod):
    baseline = {"correctness": 90.0, "completeness": 80.0, "latency": 70.0}
    current = {"correctness": 80.0, "completeness": 82.0}
    regressions = mod.detect_regressions(baseline, current, drop_threshold=5.0)
    kinds = {(r["dimension"], r["kind"]) for r in regressions}
    assert ("correctness", "regression") in kinds
    assert ("latency", "missing_measurement") in kinds
    assert ("completeness", "regression") not in kinds


def test_detect_regressions_rejects_negative_threshold(mod):
    with pytest.raises(ValueError):
        mod.detect_regressions({}, {}, drop_threshold=-1)


def test_worst_items_sorted_and_limited(mod):
    records = [rec(task="mid", c=50, comp=50, lat=50, safe=50),
               rec(task="worst", c=10, comp=10, lat=10, safe=10),
               rec(task="best", c=99, comp=99, lat=99, safe=99)]
    worst = mod.worst_items(records, top=2)
    assert [item["task_id"] for item in worst] == ["worst", "mid"]


def test_worst_items_rejects_zero_top(mod):
    with pytest.raises(ValueError):
        mod.worst_items([], top=0)


def test_pipeline_never_mutates_input(mod):
    records = [rec(text=None)]
    frozen = repr(records)
    mod.aggregate(records)
    mod.series_by_day(records)
    mod.worst_items(records)
    assert repr(records) == frozen


def test_full_rubric_sum_is_100_scale(mod):
    worst = mod.score_record(rec(c=0, comp=0, lat=0, safe=0))
    best = mod.score_record(rec(c=100, comp=100, lat=100, safe=100))
    assert worst["score"] == 0.0 and best["score"] == 100.0
