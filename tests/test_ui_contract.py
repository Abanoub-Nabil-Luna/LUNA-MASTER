# -*- coding: utf-8 -*-
"""حرس عقد الواجهة: كل `UI.<attr>` مستخدم في main.py يجب أن يوجد فعليًا في lok_ui_kit.

يمنع انهيار إقلاع الحزمة المعبأة (AttributeError داخل LUNA.exe) بسبب استدعاء
سمات غير موجودة — وهي فجوة لا تلتقطها اختبارات الوحدة العادية لأن main.py
لا يُستورد كاملًا في السويت.
"""
from __future__ import annotations

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def _ui_attrs_from_main() -> list[str]:
    src = (BASE / "main.py").read_text(encoding="utf-8")
    return sorted(set(re.findall(r"\bUI\.([A-Za-z_][A-Za-z0-9_]*)", src)))


def _kit():
    import lok_ui_kit as UI
    return UI


def test_every_ui_attr_referenced_by_main_exists_in_kit():
    kit = _kit()
    missing = [a for a in _ui_attrs_from_main() if not hasattr(kit, a)]
    assert not missing, f"main.py references UI.{missing} but lok_ui_kit does not define them"


def test_theme_name_and_palette_are_callable():
    kit = _kit()
    assert callable(kit.theme_name)
    assert callable(kit.palette)


def test_theme_name_and_palette_follow_set_theme():
    kit = _kit()
    kit.set_theme("dark_atelier")
    assert kit.theme_name() == "dark_atelier"
    palette = kit.palette()
    assert isinstance(palette, dict) and "bg" in palette
    kit.set_theme("dark")
    assert kit.theme_name() == "dark"
