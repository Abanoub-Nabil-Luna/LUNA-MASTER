# -*- coding: utf-8 -*-
"""اختبارات توزيع الشاشات المتعددة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_multi_monitor_layout.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_multi_monitor_layout", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_equal_weights_equal_split(mod):
    layout = mod.MultiMonitorLayout([
        {"monitor_id": "A", "width": 1920, "height": 1080},
        {"monitor_id": "B", "width": 1920, "height": 1080},
    ])
    placements = layout.distribute(["w1", "w2", "w3", "w4"])
    per_monitor = {}
    for placement in placements:
        per_monitor.setdefault(placement.monitor_id, []).append(placement.window_id)
    assert per_monitor == {"A": ["w1", "w2"], "B": ["w3", "w4"]}


def test_weighted_split_proportional(mod):
    layout = mod.MultiMonitorLayout([
        {"monitor_id": "A", "width": 3840, "height": 2160, "weight": 3},
        {"monitor_id": "B", "width": 1280, "height": 720, "weight": 1},
    ])
    placements = layout.distribute(["w1", "w2", "w3", "w4"])
    on_a = [p for p in placements if p.monitor_id == "A"]
    on_b = [p for p in placements if p.monitor_id == "B"]
    assert len(on_a) == 3 and len(on_b) == 1


def test_all_placements_within_bounds(mod):
    layout = mod.MultiMonitorLayout([
        {"monitor_id": "A", "width": 1920, "height": 1080},
        {"monitor_id": "B", "width": 1366, "height": 768},
    ])
    windows = [{"window_id": f"w{i}", "width": 800, "height": 600} for i in range(6)]
    for placement in layout.distribute(windows):
        monitor = next(m for m in layout.monitors() if m["monitor_id"] == placement.monitor_id)
        assert 0 <= placement.x
        assert 0 <= placement.y
        assert placement.x + 800 <= monitor["width"]
        assert placement.y + 600 <= monitor["height"]


def test_empty_windows_empty_result(mod):
    layout = mod.MultiMonitorLayout([("A", 1920, 1080)])
    assert layout.distribute([]) == []


def test_monitor_validation(mod):
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout([])
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout([("A", 0, 100)])
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout([("A", 100, "عريض")])
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout([("A", 100, 100, 0)])
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout([("A", 100, 100), ("A", 200, 200)])


def test_window_validation(mod):
    layout = mod.MultiMonitorLayout([("A", 1920, 1080)])
    for bad in ([42], [{"window_id": "", "width": 10, "height": 10}],
                [{"window_id": "w", "width": -5, "height": 10}],
                [{"window_id": "w", "width": True, "height": 10}]):
        with pytest.raises(mod.LayoutError):
            layout.distribute(bad)


def test_too_large_window_rejected(mod):
    layout = mod.MultiMonitorLayout([("A", 800, 600)])
    with pytest.raises(mod.LayoutError) as exc:
        layout.distribute([("كبير", 1000, 700)])
    assert "لا تتسع" in str(exc.value)


def test_max_monitors_cap(mod):
    monitors = [(f"M{i}", 800, 600) for i in range(mod.MAX_MONITORS + 1)]
    with pytest.raises(mod.LayoutError):
        mod.MultiMonitorLayout(monitors)


def test_tuple_form_accepted(mod):
    layout = mod.MultiMonitorLayout([("A", 1920, 1080, 2), ("B", 800, 600)])
    placements = layout.distribute(["w1", "w2", "w3"])
    assert {p.monitor_id for p in placements} == {"A", "B"}
