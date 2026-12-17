# -*- coding: utf-8 -*-
"""اختبارات باني قائمة الدرج — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_tray_menu_builder.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tray_menu_builder", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_basic_build_order_preserved(mod):
    builder = mod.TrayMenuBuilder()
    builder.add_item("open", "فتح")
    builder.add_separator()
    builder.add_item("quit", "خروج", enabled=False)
    result = builder.build()
    assert [item["id"] for item in result["items"]] == ["open", "quit"]
    assert result["separators"] == 1
    assert result["items"][1]["enabled"] is False


def test_max_items_drops_overflow_with_count(mod):
    builder = mod.TrayMenuBuilder(max_items=3)
    for index in range(5):
        builder.add_item(f"i{index}", f"عنصر {index}")
    result = builder.build()
    assert result["visible_items"] == 3
    assert result["dropped"] == 2
    assert [item["id"] for item in result["items"]] == ["i0", "i1", "i2"]


def test_leading_trailing_and_double_separators_removed(mod):
    builder = mod.TrayMenuBuilder()
    builder.add_separator()
    builder.add_separator()
    builder.add_item("a", "أ")
    builder.add_separator()
    builder.add_separator()
    builder.add_item("b", "ب")
    builder.add_separator()
    result = builder.build()
    assert result["separators"] == 1
    assert result["visible_items"] == 2


def test_separator_only_menu_is_empty(mod):
    builder = mod.TrayMenuBuilder()
    builder.add_separator()
    builder.add_separator()
    result = builder.build()
    assert result["items"] == []
    assert result["separators"] == 0


def test_duplicate_id_rejected(mod):
    builder = mod.TrayMenuBuilder()
    builder.add_item("open", "فتح")
    with pytest.raises(mod.TrayError) as exc:
        builder.add_item("open", "فتح 2")
    assert "مكرر" in str(exc.value)


def test_item_validation(mod):
    builder = mod.TrayMenuBuilder()
    for bad_id in ("", "   ", None, 42):
        with pytest.raises(mod.TrayError):
            builder.add_item(bad_id, "ملصق")
    for bad_label in ("", "   ", None):
        with pytest.raises(mod.TrayError):
            builder.add_item("x", bad_label)
    with pytest.raises(mod.TrayError):
        builder.add_item("x", "س" * 41)
    with pytest.raises(mod.TrayError):
        builder.add_item("x", "ملصق", enabled="نعم")


def test_max_items_validation(mod):
    for bad in (0, 31, True, "خمسة", 2.5):
        with pytest.raises(mod.TrayError):
            mod.TrayMenuBuilder(max_items=bad)


def test_build_shape(mod):
    builder = mod.TrayMenuBuilder()
    builder.add_item("a", "أ")
    result = builder.build()
    assert set(result) == {"items", "separators", "dropped", "visible_items"}
    assert set(result["items"][0]) == {"id", "label", "enabled"}
