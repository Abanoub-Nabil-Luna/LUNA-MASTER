# -*- coding: utf-8 -*-
"""اختبارات تلميحات اختصارات القوائم — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_menu_shortcut_hints.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_menu_shortcut_hints", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_normalize_reorders(mod):
    assert mod.normalize_combo("o+ctrl") == "ctrl+o"
    assert mod.normalize_combo(["SHIFT", "N"]) == "shift+n"


def test_normalize_rejections(mod):
    for bad in ("", "+", "ctrl+alt", 42, None, []):
        with pytest.raises(mod.HintsError):
            mod.normalize_combo(bad)


def test_render_with_hint(mod):
    menu = mod.MenuShortcutHints()
    menu.add("فتح", "Ctrl+O")
    menu.add("حفظ", "ctrl+s")
    assert menu.render() == ["فتح\tctrl+o", "حفظ\tctrl+s"]


def test_render_without_hint(mod):
    menu = mod.MenuShortcutHints()
    menu.add("حول")
    assert menu.render() == ["حول"]


def test_duplicate_hint_rejected(mod):
    menu = mod.MenuShortcutHints()
    menu.add("فتح", "ctrl+o")
    with pytest.raises(mod.HintsError) as exc:
        menu.add("فتح بسرعة", "O+CTRL")
    assert "مستخدم مسبقًا" in str(exc.value)


def test_hidden_items_excluded(mod):
    menu = mod.MenuShortcutHints()
    menu.add("ظاهر", "ctrl+a")
    menu.add("مخفي", "ctrl+h", hidden=True)
    rendered = menu.render()
    assert rendered == ["ظاهر\tctrl+a"]
    assert menu.count() == 2
    assert menu.count(visible_only=True) == 1


def test_shortcuts_map(mod):
    menu = mod.MenuShortcutHints()
    menu.add("نسخ", "ctrl+c")
    menu.add("لصق", "ctrl+v")
    assert menu.shortcuts() == {"ctrl+c": "نسخ", "ctrl+v": "لصق"}


def test_label_with_tab_rejected(mod):
    menu = mod.MenuShortcutHints()
    with pytest.raises(mod.HintsError):
        menu.add("ملصق\tمزروع")


def test_add_validation(mod):
    menu = mod.MenuShortcutHints()
    for bad_label in ("", "   ", None, 42):
        with pytest.raises(mod.HintsError):
            menu.add(bad_label)
    with pytest.raises(mod.HintsError):
        menu.add("س" * 61)
    with pytest.raises(mod.HintsError):
        menu.add("عنصر", "ctrl+x", hidden="نعم")


def test_render_tab_validation(mod):
    menu = mod.MenuShortcutHints()
    menu.add("عنصر")
    for bad_tab in ("", None, 42, "فاصل-طويل-جدا"):
        with pytest.raises(mod.HintsError):
            menu.render(tab=bad_tab)


def test_custom_two_char_tab(mod):
    menu = mod.MenuShortcutHints()
    menu.add("بحث", "ctrl+f")
    assert menu.render(tab=" … ") == ["بحث … ctrl+f"]
