# -*- coding: utf-8 -*-
"""اختبارات ارتباط التوقعات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_forecast_correlation.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_forecast_correlation", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_aligned_pairs_drops_pairwise(mod):
    series = mod.aligned_pairs([1, None, 3, 4], [2, 5, None, 8])
    assert series.predicted == (1.0, 4.0)
    assert series.actual == (2.0, 8.0)
    with pytest.raises(ValueError):
        mod.aligned_pairs([1, 2], [1])


def test_pearson_perfect_and_inverse(mod):
    up = mod.aligned_pairs([1, 2, 3, 4], [2, 4, 6, 8])
    assert mod.pearson(up) == 1.0
    down = mod.aligned_pairs([1, 2, 3, 4], [8, 6, 4, 2])
    assert mod.pearson(down) == -1.0


def test_pearson_none_for_flat_or_short(mod):
    assert mod.pearson(mod.aligned_pairs([5, 5, 5], [1, 2, 3])) is None
    assert mod.pearson(mod.aligned_pairs([1], [1])) is None


def test_bias_and_rmse(mod):
    series = mod.aligned_pairs([10, 10, 10], [8, 8, 8])
    assert mod.bias(series) == 2.0
    assert mod.rmse(series) == 2.0
    empty = mod.aligned_pairs([], [])
    assert mod.rmse(empty) is None
    assert mod.bias(empty) == 0.0


def test_k_anonymize_merges_small_buckets(mod):
    buckets = mod.k_anonymize_buckets([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], k=3, bucket_count=4)
    assert all(b["count"] >= 3 for b in buckets)
    labels = [b["label"] for b in buckets]
    assert all(label.startswith("سلة") or label == "سلة مدمجة" for label in labels)
    with pytest.raises(ValueError):
        mod.k_anonymize_buckets([1, 2], k=1)
    with pytest.raises(ValueError):
        mod.k_anonymize_buckets([1, 2], k=3, bucket_count=0)


def test_k_anonymize_empty(mod):
    assert mod.k_anonymize_buckets([], k=3) == []


def test_correlation_report_shape_and_privacy(mod):
    report = mod.correlation_report([1, 2, 3, None, 5], [2, 2, 5, 9, 3], privacy_k=2)
    assert report["pairs"] == 4
    assert report["pearson"] is not None
    assert len(report["error_buckets"]) >= 1
    assert all(b["count"] >= 2 for b in report["error_buckets"])


def test_report_never_mutates_inputs(mod):
    predicted = [1, 2, None, 4]
    actual = [2, None, 3, 4]
    frozen = (tuple(predicted), tuple(actual))
    mod.correlation_report(predicted, actual)
    assert (tuple(predicted), tuple(actual)) == frozen
