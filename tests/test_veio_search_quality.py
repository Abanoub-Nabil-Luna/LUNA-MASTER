# -*- coding: utf-8 -*-
"""اختبارات جودة نتائج البحث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_search_quality.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_search_quality", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def result(rid="r1", title="عنوان", snippet="مقطع", source="web", fetched="2026-12-16T10:00:00"):
    return {"result_id": rid, "title": title, "snippet": snippet,
            "url": "https://x/" + rid, "source": source, "fetched_at": fetched}


NOW = "2026-12-17T12:00:00"


def test_empty_batch_zero_score(mod):
    report = mod.evaluate_results([], "سؤال", now_iso=NOW)
    assert report["count"] == 0 and report["score"] == 0.0


def test_coverage_counts_token_hits(mod):
    items = [result(title="سعر البيتكوين اليوم", snippet="تحليل سعر")]
    report = mod.evaluate_results(items, "سعر البيتكوين", now_iso=NOW)
    assert report["components"]["coverage"] == 1.0
    partial = mod.evaluate_results(items, "سعر البيتكوين والذهب", now_iso=NOW)
    assert 0 < partial["components"]["coverage"] < 1


def test_diversity_capped_by_three_sources(mod):
    items = [result(rid=f"r{i}", source=f"s{i}") for i in range(5)]
    report = mod.evaluate_results(items, "سؤال عام", now_iso=NOW)
    assert report["components"]["diversity"] == 1.0
    single = [result(rid=f"x{i}", source="one") for i in range(5)]
    solo = mod.evaluate_results(single, "سؤال", now_iso=NOW)
    assert solo["components"]["diversity"] < 1.0


def test_freshness_marks_stale_and_missing(mod):
    fresh_item = result("fresh", fetched="2026-12-17T11:00:00")
    stale_item = result("stale", fetched="2026-01-01T00:00:00")
    no_date = result("nodate", fetched="")
    report = mod.evaluate_results([fresh_item, stale_item, no_date], "سؤال", now_iso=NOW)
    assert set(report["stale_ids"]) == {"stale", "nodate"}
    assert report["components"]["freshness"] == pytest.approx(1 / 3)


def test_dedupe_by_normalized_title(mod):
    items = [result("a", title="  سعر   البيتكوين  "), result("b", title="سعر البيتكوين")]
    report = mod.evaluate_results(items, "سعر", now_iso=NOW)
    assert report["duplicate_ids"] == ["b"]
    assert report["components"]["dedupe"] == 0.5


def test_score_composite_weights(mod):
    items = [
        result(rid=f"r{i}", source=f"s{i}", title=f"س{i}") for i in range(3)
    ] + [result(rid="dup", title="س0")]
    report = mod.evaluate_results(items, "س0", now_iso=NOW)
    expected = sum(report["components"][name] * weight for name, weight in report["weights"].items())
    assert report["score"] == pytest.approx(round(expected * 100, 1))
    assert report["weights"]["coverage"] == 0.40


def test_quality_score_guards(mod):
    with pytest.raises(ValueError):
        mod.quality_score({})
    with pytest.raises(ValueError):
        mod.quality_score({"components": {"coverage": 1}})
    assert mod.quality_score({"components": {"x": 1}, "score": 50}) == 50.0


def test_non_mapping_results_ignored_in_dedupe(mod):
    report = mod.dedupe_results([result("ok"), "خيط", None])
    assert report["kept"] == 1 and report["dropped"] == 0
