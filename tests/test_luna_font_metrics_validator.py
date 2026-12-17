# -*- coding: utf-8 -*-
"""اختبارات مدقق مقاييس الخط — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_font_metrics_validator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_font_metrics_validator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GOOD = [
    {"size_px": 14, "line_height": 1.6, "weight": "normal", "role": "body"},
    {"size_px": 12, "line_height": 1.4, "weight": "normal", "role": "secondary"},
    {"size_px": 20, "line_height": 1.3, "weight": "bold", "role": "heading"},
]


def test_valid_scale_passes_clean(mod):
    report = mod.validate_font_scale(GOOD)
    assert report["ok"] is True and report["issues"] == []
    assert len(report["scales"]) == 3


def test_small_body_size_corrected(mod):
    report = mod.validate_font_scale([{"size_px": 9, "role": "body"}])
    assert report["ok"] is False
    assert report["scales"][0]["size_px"] == mod.MIN_BODY
    assert any("صُحّح" in issue for issue in report["issues"])


def test_secondary_minimum_is_lower(mod):
    report = mod.validate_font_scale([{"size_px": 10, "role": "secondary"}])
    assert report["ok"] is True  # 10 مقبول للثانوي
    report2 = mod.validate_font_scale([{"size_px": 9, "role": "secondary"}])
    assert report2["scales"][0]["size_px"] == 10


def test_bold_secondary_downgraded(mod):
    report = mod.validate_font_scale([{"size_px": 12, "role": "secondary", "weight": "bold"}])
    assert report["scales"][0]["weight"] == "normal"
    assert any("خُفّف" in issue for issue in report["issues"])


def test_too_many_steps_flagged(mod):
    many = [{"size_px": 10 + i, "role": "body"} for i in range(8)]
    report = mod.validate_font_scale(many)
    assert any("يتجاوز" in issue for issue in report["issues"])


def test_validation_rejects_bad_scales(mod):
    for bad in ({"size_px": 7}, {"size_px": 100}, {"size_px": "كبير"},
                {"size_px": 12, "line_height": 1.0}, {"size_px": 12, "line_height": 3.0},
                {"size_px": 12, "weight": "light"}, {"size_px": 12, "role": "mystery"}):
        with pytest.raises(mod.FontError):
            mod.validate_font_scale([bad])
    with pytest.raises(mod.FontError):
        mod.validate_font_scale([])
    with pytest.raises(mod.FontError):
        mod.validate_font_scale(["نص"])


def test_contrast_ratios(mod):
    black_white = mod.readable_pair("#000000", "#FFFFFF")
    assert black_white["ratio"] == 21.0
    assert black_white["aaa_normal"] is True
    same = mod.readable_pair("#808080", "#7F7F7F")
    assert same["aa_normal"] is False and same["aa_large"] is False


def test_contrast_invalid_hex(mod):
    for bad in ("#12345", "red", "#GGGGGG", ""):
        with pytest.raises(mod.FontError):
            mod.readable_pair(bad, "#FFFFFF")


def test_contrast_symmetric(mod):
    a = mod.readable_pair("#333333", "#EEEEEE")
    b = mod.readable_pair("#EEEEEE", "#333333")
    assert a["ratio"] == b["ratio"]
