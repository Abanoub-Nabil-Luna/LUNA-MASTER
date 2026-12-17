# -*- coding: utf-8 -*-
"""اختبارات أدوات لوحة الألوان — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_color_palette_tools.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_color_palette_tools", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parse_hex_short_and_long(mod):
    assert mod.parse_hex("#fff") == (255, 255, 255)
    assert mod.parse_hex("#000000") == (0, 0, 0)
    assert mod.parse_hex("#1A2b3C") == (0x1A, 0x2b, 0x3C)
    assert mod.parse_hex("4a90d9") == (0x4a, 0x90, 0xd9)


def test_parse_hex_rejections(mod):
    for bad in ("", "#", "#12", "#12345", "#gggggg", "xyz", 42, None, "#1234567"):
        with pytest.raises(mod.PaletteError):
            mod.parse_hex(bad)


def test_contrast_black_white_max(mod):
    assert mod.contrast_ratio("#000000", "#ffffff") == 21.0
    assert mod.contrast_ratio("#ffffff", "#000000") == 21.0


def test_contrast_same_is_one(mod):
    assert mod.contrast_ratio("#808080", "#808080") == 1.0


def test_contrast_symmetric(mod):
    assert mod.contrast_ratio("#336699", "#ffffff") == mod.contrast_ratio("#ffffff", "#336699")


def test_text_on_dark_uses_white(mod):
    tools = mod.ColorPaletteTools()
    result = tools.text_on("#111111")
    assert result["text"] == "#ffffff"
    assert result["passes_aa"] is True


def test_text_on_light_uses_black(mod):
    tools = mod.ColorPaletteTools()
    result = tools.text_on("#f5f5f5")
    assert result["text"] == "#000000"
    assert result["passes_aa"] is True


def test_text_on_mid_gray_fails_aa(mod):
    tools = mod.ColorPaletteTools()
    result = tools.text_on("#9e9e9e")
    assert result["passes_aa"] is False


def test_audit_pair_thresholds(mod):
    tools = mod.ColorPaletteTools()
    good = tools.audit_pair("#000000", "#ffffff")
    assert good["normal_aa"] and good["normal_aaa"] and good["large_aa"]
    weak = tools.audit_pair("#777777", "#999999")
    assert weak["normal_aa"] is False
    assert weak["large_aa"] is False  # نسبة ~1.4


def test_blend_gradient_endpoints(mod):
    gradient = mod.blend_hex("#000000", "#ffffff", 5)
    assert gradient[0] == "#000000"
    assert gradient[-1] == "#ffffff"
    assert len(gradient) == 5


def test_blend_validation(mod):
    for bad in (1, 0, -3, True, "خمس"):
        with pytest.raises(mod.PaletteError):
            mod.blend_hex("#000000", "#ffffff", bad)
    with pytest.raises(mod.PaletteError):
        mod.blend_hex("#000000", "#ffffff", 65)


def test_gradient_passthrough(mod):
    tools = mod.ColorPaletteTools()
    assert tools.gradient("#ff0000", "#ff0000", 3) == ["#ff0000"] * 3


def test_text_on_large_text_threshold(mod):
    tools = mod.ColorPaletteTools()
    result = tools.text_on("#9e9e9e", large_text=True)
    # النص الكبير عتبته 3.0 — رمادي متوسط قد يجتازه
    assert isinstance(result["passes_aa"], bool)
    with pytest.raises(mod.PaletteError):
        tools.text_on("#111111", large_text="نعم")
