# -*- coding: utf-8 -*-
"""اختبارات اللوحة الآمنة لعمى الألوان — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_color_blind_safe_palette.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_color_blind_safe_palette", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_okabe_ito_has_8_colors(mod):
    assert len(mod.OKABE_ITO) == 8
    assert len(mod.OKABE_ORDER) == 8
    assert all(hex_value.startswith("#") and len(hex_value) == 7
               for hex_value in mod.OKABE_ITO.values())


def test_assignment_sequential(mod):
    palette = mod.ColorBlindSafePalette()
    first = palette.assign(0)
    second = palette.assign(1)
    assert first["name"] == "black"
    assert second["name"] == "orange"


def test_cycling_wraps_at_8(mod):
    palette = mod.ColorBlindSafePalette()
    assert palette.assign(8)["name"] == "black"
    assert palette.assign(9)["name"] == "orange"
    assert palette.assign(15)["name"] == "reddish_purple"


def test_start_index_shifts(mod):
    palette = mod.ColorBlindSafePalette(start_index=5)
    assert palette.assign(0)["name"] == "blue"
    assert palette.assign(3)["name"] == "black"  # (5+3) mod 8


def test_assign_validation(mod):
    palette = mod.ColorBlindSafePalette()
    for bad in (-1, True, "أحمر", 1.5, None):
        with pytest.raises(mod.PaletteAssignError):
            palette.assign(bad)


def test_assign_many_count_validation(mod):
    palette = mod.ColorBlindSafePalette()
    assert len(palette.assign_many(3)) == 3
    with pytest.raises(mod.PaletteAssignError):
        palette.assign_many(0)
    with pytest.raises(mod.PaletteAssignError):
        palette.assign_many(65)


def test_pair_distinct(mod):
    palette = mod.ColorBlindSafePalette()
    assert palette.pair_distinct(0, 1) is True
    assert palette.pair_distinct(0, 8) is False  # نفس الدورة
    assert palette.pair_distinct(2, 10) is False


def test_start_validation(mod):
    for bad in (-1, 8, True, "أزرق", 0.5):
        with pytest.raises(mod.PaletteAssignError):
            mod.ColorBlindSafePalette(start_index=bad)


def test_all_colors_order_stable(mod):
    palette = mod.ColorBlindSafePalette()
    colors = palette.all_colors()
    assert [item["name"] for item in colors] == list(mod.OKABE_ORDER)


def test_assign_many_shapes(mod):
    palette = mod.ColorBlindSafePalette()
    assigned = palette.assign_many(2)
    assert assigned[0] == {"category": 0, "name": "black", "hex": "#000000"}
