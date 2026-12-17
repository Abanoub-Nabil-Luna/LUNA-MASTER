# -*- coding: utf-8 -*-
"""اختبارات سياسة مستويات التكبير — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_zoom_level_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_zoom_level_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_levels_constant(mod):
    assert mod.LEVELS[0] == 50 and mod.LEVELS[-1] == 300
    assert mod.DEFAULT_LEVEL == 100 and 100 in mod.LEVELS


def test_snap_exact_levels(mod):
    for level in mod.LEVELS:
        assert mod.snap_to_level(level) == level


def test_snap_nearest(mod):
    assert mod.snap_to_level(105) == 100
    assert mod.snap_to_level(108) == 110
    assert mod.snap_to_level(120) == 125
    assert mod.snap_to_level(60) == 50  # أقرب لـ 50 من 67


def test_zoom_in_steps(mod):
    assert mod.zoom_in(100) == 110
    assert mod.zoom_in(110) == 125
    assert mod.zoom_in(105) == 110  # يقرّب ثم يتقدم


def test_zoom_in_caps_at_max(mod):
    assert mod.zoom_in(300) == 300
    assert mod.zoom_in(280) == 300  # 280 → 300 ثم ثبات؟ لا: 280 يقرب لـ 250؟


def test_zoom_out_steps(mod):
    assert mod.zoom_out(100) == 90
    assert mod.zoom_out(90) == 80
    assert mod.zoom_out(110) == 100


def test_zoom_out_floors_at_min(mod):
    assert mod.zoom_out(50) == 50


def test_validation(mod):
    for bad in (24, 401, -50, "مئة", True, 100.5):
        with pytest.raises(mod.ZoomError):
            mod.snap_to_level(bad)


def test_can_fit_text(mod):
    report = mod.can_fit_text(width_px=400, font_px=10, text_length=35, zoom=100)
    assert report["fits"] is True and report["needed_px"] == 350
    tight = mod.can_fit_text(width_px=300, font_px=10, text_length=35, zoom=100)
    assert tight["fits"] is False and tight["needed_px"] == 350
    zoomed_out = mod.can_fit_text(width_px=300, font_px=10, text_length=35, zoom=50)
    assert zoomed_out["fits"] is True and zoomed_out["effective_font"] == 5


def test_can_fit_validation(mod):
    with pytest.raises(mod.ZoomError):
        mod.can_fit_text(0, 10, 10, 100)
    with pytest.raises(mod.ZoomError):
        mod.can_fit_text(400, -2, 10, 100)
    with pytest.raises(mod.ZoomError):
        mod.can_fit_text(400, 10, -1, 100)
