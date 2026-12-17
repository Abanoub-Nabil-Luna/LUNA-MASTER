# -*- coding: utf-8 -*-
"""اختبارات انطباق النوافذ — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_window_snapping.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_window_snapping", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def snap(mod):
    return mod.WindowSnapping(1920, 1080)


def test_left_snap(snap):
    result = snap.suggest(4, 300, 800, 600)
    assert result["region"] == "left"
    assert result["rect"] == [0, 0, 960, 1080]


def test_right_snap(snap):
    result = snap.suggest(1108, 300, 800, 600)
    assert result["region"] == "right"


def test_top_snap(snap):
    result = snap.suggest(500, 0, 900, 500)
    assert result["region"] == "top"


def test_quarter_snap_takes_priority(snap):
    result = snap.suggest(2, 2, 600, 400)
    assert result["region"] == "top_left"
    assert result["rect"] == [0, 0, 960, 540]


def test_center_no_snap(snap):
    result = snap.suggest(500, 300, 900, 500)
    assert result["region"] == "none"
    assert result["rect"] is None


def test_threshold_respected(snap):
    outside = snap.suggest(20, 300, 800, 600)
    assert outside["region"] == "none"
    strict = mod.WindowSnapping(1920, 1080, threshold=30)
    assert strict.suggest(20, 300, 800, 600)["region"] == "left"


def test_alternatives_offered(snap):
    result = snap.suggest(2, 2, 600, 400)
    assert "alternatives" in result
    assert all(alt["region"] != result["region"] for alt in result["alternatives"])


def test_snap_rect_direct(snap, mod):
    assert snap.snap_rect("bottom_right") == [960, 540, 960, 540]
    assert snap.snap_rect("none") is None
    with pytest.raises(mod.SnapError):
        snap.snap_rect("diagonal")


def test_init_validation(mod):
    for bad in (0, -5, True, "عريض", None):
        with pytest.raises(mod.SnapError):
            mod.WindowSnapping(bad, 1080)
        with pytest.raises(mod.SnapError):
            mod.WindowSnapping(1920, bad)
    for bad_threshold in (0, 101, -1, True, 1.5):
        with pytest.raises(mod.SnapError):
            mod.WindowSnapping(1920, 1080, threshold=bad_threshold)


def test_suggest_validation(snap, mod):
    for bad in (-1, "خمسة", None, 2.5):
        with pytest.raises(mod.SnapError):
            snap.suggest(bad, 0, 10, 10)
    with pytest.raises(mod.SnapError):
        snap.suggest(0, 0, 0, 10)


def test_all_regions_have_labels(mod):
    for region, label in mod.REGIONS.items():
        assert isinstance(label, str) and label
