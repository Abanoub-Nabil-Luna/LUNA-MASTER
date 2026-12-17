# -*- coding: utf-8 -*-
"""اختبارات مقاييس الأدوات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_tool_metrics.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tool_metrics", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def call(tool="search", ok=True, ms=None):
    event = {"tool": tool, "ok": ok}
    if ms is not None:
        event["duration_ms"] = ms
    return event


def test_empty_log_gives_empty_summary(mod):
    report = mod.summarize_tool_calls([])
    assert report["cards"] == [] and report["tools"] == 0 and report["skipped"] == []


def test_counts_and_error_rate(mod):
    report = mod.summarize_tool_calls([
        call(ok=True), call(ok=False), call(ok=True),
    ])
    card = report["cards"][0]
    assert card.calls == 3 and card.successes == 2 and card.failures == 1
    assert card.error_rate == pytest.approx(0.3333)


def test_avg_and_max_from_recorded_durations(mod):
    report = mod.summarize_tool_calls([
        call(ms=100), call(ms=300), call(ok=False, ms=200),
    ])
    card = report["cards"][0]
    assert card.avg_ms == pytest.approx(200.0)
    assert card.max_ms == 300.0


def test_no_durations_zero_metrics(mod):
    card = mod.summarize_tool_calls([call(), call(ok=False)])["cards"][0]
    assert card.avg_ms == 0.0 and card.max_ms == 0.0


def test_skips_malformed_and_counts(mod):
    report = mod.summarize_tool_calls([
        "خيط", {"ok": True}, {"tool": ""}, {"tool": "x", "ok": "نعم"},
        {"tool": "x", "ok": True, "duration_ms": -1}, call(),
    ])
    assert report["tools"] == 1
    assert report["cards"][0].calls == 1
    assert len(report["skipped"]) == 5
    assert any("بلا أداة" in s for s in report["skipped"])
    assert any("غير بولية" in s for s in report["skipped"])
    assert any("مدة غير صالحة" in s for s in report["skipped"])


def test_cards_sorted_by_tool_name(mod):
    report = mod.summarize_tool_calls([
        call("zeta", ok=True), call("alpha", ok=True), call("mid", ok=True),
    ])
    assert [card.tool for card in report["cards"]] == ["alpha", "mid", "zeta"]


def test_noisiest_deterministic(mod):
    report = mod.summarize_tool_calls([
        call("b", ok=True), call("b", ok=True), call("a", ok=True),
        call("c", ok=True),
    ])
    top = mod.noisiest_tools(report["cards"], top=2)
    assert [card.tool for card in top] == ["b", "a"]
    assert mod.noisiest_tools(report["cards"], top=10)[2].tool == "c"


def test_noisiest_validation(mod):
    with pytest.raises(mod.ToolMetricsError):
        mod.noisiest_tools([], top=0)
    with pytest.raises(mod.ToolMetricsError):
        mod.noisiest_tools([], top=1.5)


def test_card_dict_shape(mod):
    card = mod.summarize_tool_calls([call(ms=50)])["cards"][0]
    assert set(card.to_dict()) == {"tool", "calls", "successes", "failures", "avg_ms", "max_ms", "error_rate"}
