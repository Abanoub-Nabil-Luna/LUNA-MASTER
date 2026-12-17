# -*- coding: utf-8 -*-
"""اختبارات نموذج عرض القياسات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_metrics_viewmodel.py"

if str(ROOT) not in sys_path_guard():
    pass


def sys_path_guard():
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return sys.path


@pytest.fixture(scope="module")
def mod():
    import sys
    sys_path_guard()
    spec = importlib.util.spec_from_file_location("veio_metrics_viewmodel", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ev(level="error", component="fs", ts="2026-12-17T10:00:00", message=""):
    return {"level": level, "component": component, "ts": ts, "message": message}


def test_thresholds_ordering(mod):
    with pytest.raises(ValueError):
        mod.HealthThresholds(green_max=10, yellow_max=5)
    mod.HealthThresholds(green_max=5, yellow_max=5)


def test_error_rate_zero_and_window(mod):
    assert mod.error_rate([]) == 0.0
    assert mod.error_rate([ev(), ev()]) == 2.0
    assert mod.error_rate([ev(), ev()], window_minutes=120) == 1.0


def test_error_rate_ignores_non_errors_and_bad_ts(mod):
    events = [ev(level="info"), ev(level="warning"), ev(ts="تالف")]
    assert mod.error_rate(events) == 0.0


def test_zscore_spikes_and_dips(mod):
    counts = [2, 2, 2, 20, 2, 2, 1]
    anomalies = mod.zscore_anomalies(counts, threshold=2.0)
    assert any(a["kind"] == "spike" and a["index"] == 3 for a in anomalies)
    flat = mod.zscore_anomalies([5, 5, 5, 5])
    assert flat == []
    assert mod.zscore_anomalies([1, 2]) == []
    with pytest.raises(ValueError):
        mod.zscore_anomalies([1, 2, 3], threshold=0)


def test_top_components_sorted_and_limited(mod):
    events = [ev(component="b"), ev(component="b"), ev(component="a"),
              ev(component="c", level="info"), ev(component=" ")]
    top = mod.top_components(events, limit=2)
    assert top[0] == {"component": "b", "errors": 2}
    assert top[1] == {"component": "a", "errors": 1}
    assert len(top) == 2
    with pytest.raises(ValueError):
        mod.top_components([], limit=0)


def test_health_status_bands(mod):
    many = [ev() for _ in range(30)]
    red = mod.health_status(many, window_minutes=60)
    assert red["status"] == "red"
    few = [ev()]
    green = mod.health_status(few, window_minutes=60)
    assert green["status"] == "green"
    mid = mod.health_status([ev() for _ in range(10)], window_minutes=60)
    assert mid["status"] == "yellow"


def test_dashboard_totals_and_unknown_levels(mod):
    events = [ev(), ev(level="warning"), ev(level="info"), ev(level="fatal")]
    board = mod.dashboard_rows(events)
    assert board["totals"] == {"error": 1, "warning": 1, "info": 1, "unknown_level": 1}
    assert board["health"]["status"] in ("green", "yellow", "red")


def test_dashboard_series_excludes_missing_time(mod):
    events = [ev(), ev(ts="بدون زمن")]
    board = mod.dashboard_rows(events, interval_minutes=30)
    buckets = [row["bucket_epoch"] for row in board["series"]]
    assert "بدون_زمن" not in buckets


def test_dashboard_anomalies_passthrough(mod):
    series_counts = [1, 1, 1, 1, 40, 1, 1, 1]
    events = []
    for index, count in enumerate(series_counts):
        for k in range(count):
            events.append(ev(ts=f"2026-12-17T{index:02d}:00:00"))
    board = mod.dashboard_rows(events, interval_minutes=60, anomaly_threshold=2.0)
    assert any(a["kind"] == "spike" for a in board["anomalies"])


def test_rate_consistency_between_health_and_totals(mod):
    events = [ev() for _ in range(5)]
    board = mod.dashboard_rows(events)
    assert board["totals"]["error"] == 5
    assert board["health"]["error_rate"] == 5.0
