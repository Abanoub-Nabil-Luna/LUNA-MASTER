# -*- coding: utf-8 -*-
"""اختبارات أدوات النص ثنائي الاتجاه — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_rtl_text_utils.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_rtl_text_utils", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_direction_detection(mod):
    assert mod.detect_direction("مرحبًا بالعالم") == "rtl"
    assert mod.detect_direction("Hello world") == "ltr"
    assert mod.detect_direction("  12345  ") == "rtl"  # محايد ⇒ الافتراضي
    assert mod.detect_direction("") == "rtl"
    # لاتيني أولًا وإن كان فيه عربي بعده
    assert mod.detect_direction("fix مشكلة") == "ltr"


def test_first_strong_wins(mod):
    assert mod.detect_direction("٢٣ سنة") == "rtl"  # أرقام هندية محايدة
    assert mod.detect_direction("code: كود") == "ltr"


def test_normalize_removes_direction_marks(mod):
    dirty = mod.RTL_MARK + "نص" + mod.LTR_MARK + " مختلط" + mod.RTL_MARK
    assert mod.normalize_rtl_text(dirty) == "نص مختلط"
    assert mod.normalize_rtl_text("  نص   متباعد  ") == "نص متباعد"


def test_clip_short_text_untouched(mod):
    assert mod.clip_rtl("سطر قصير") == "سطر قصير"


def test_clip_on_word_boundary_with_diacritics(mod):
    long_text = "كلمة " * 30
    clipped = mod.clip_rtl(long_text, limit=50)
    assert clipped.endswith("…")
    assert not clipped[:-1].endswith(" ")
    assert len(clipped) <= 51


def test_clip_keeps_attached_diacritics(mod):
    text = "مُحَمَّد " + "كلمة " * 30
    clipped = mod.clip_rtl(text, limit=8)
    assert clipped.startswith("مُحَمَّد")  # التشكيل التزم بأساسه


def test_clip_validation(mod):
    for bad in (9, 0, -5, True, "عشرون"):
        with pytest.raises(ValueError):
            mod.clip_rtl("نص", limit=bad)


def test_split_bidi_lines(mod):
    report = mod.split_bidi_lines(["سطر عربي", "English line", "٤٢", 42, None])
    assert report["rtl_count"] == 2 and report["ltr_count"] == 1
    assert report["skipped"] == 2
    assert "٤٢" in report["rtl"]  # محايد يذهب لليمين افتراضيًا


def test_marks_constants(mod):
    assert mod.RTL_MARK == "\u200f" and mod.LTR_MARK == "\u200e"
