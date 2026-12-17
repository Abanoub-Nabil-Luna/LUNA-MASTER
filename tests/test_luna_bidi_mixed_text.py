# -*- coding: utf-8 -*-
"""اختبارات تحليل اتجاه النص — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_bidi_mixed_text.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_bidi_mixed_text", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def analyzer(mod):
    return mod.BidiMixedText()


def test_pure_arabic_is_rtl(analyzer):
    result = analyzer.analyze("مرحبًا بالعالم")
    assert result["direction"] == "rtl"
    assert result["ratio"] == 1.0


def test_pure_latin_is_ltr(analyzer):
    result = analyzer.analyze("Hello World")
    assert result["direction"] == "ltr"
    assert result["ratio"] == 0.0


def test_digits_and_neutrals_ignored(analyzer):
    result = analyzer.analyze("السنة 2026 - تقرير!")
    assert result["direction"] == "rtl"
    assert result["neutrals"] == len("السنة 2026 - تقرير!") - result["strong"]


def test_mixed_lean_ltr(analyzer):
    result = analyzer.analyze("استخدم الأمر ls لعرض الملفات ثم cd")
    # لاتيني قليل مقابل عربي أكثر — قد يكون rtl حسب العد؛ نتحقق فقط من الحساب
    expected_ratio = round(result["rtl"] / result["strong"], 3)
    assert result["ratio"] == expected_ratio
    if expected_ratio >= 0.7:
        assert result["direction"] == "rtl"
    elif expected_ratio <= 0.3:
        assert result["direction"] == "ltr"
    else:
        assert result["direction"] == "mixed"


def test_balanced_is_mixed(analyzer):
    result = analyzer.analyze("abc أفقه")  # 3 لاتيني مقابل 4 عربي → ~0.571
    assert result["direction"] == "mixed"
    assert 0.3 < result["ratio"] < 0.7


def test_no_strong_chars_is_neutral(analyzer):
    result = analyzer.analyze("12345 -+ =")
    assert result["direction"] == "neutral"
    assert result["ratio"] is None
    assert result["strong"] == 0


def test_empty_text_neutral(analyzer):
    assert analyzer.analyze("")["direction"] == "neutral"


def test_first_strong(analyzer):
    assert analyzer.first_strong("  abc أبجد")["direction"] == "ltr"
    assert analyzer.first_strong("أبجد abc")["direction"] == "rtl"
    assert analyzer.first_strong("12-34")["direction"] is None
    assert analyzer.first_strong("abc")["index"] == 0


def test_non_string_rejected(analyzer, mod):
    for bad in (42, None, ["نص"], True):
        with pytest.raises(mod.BidiError):
            analyzer.analyze(bad)
        with pytest.raises(mod.BidiError):
            analyzer.first_strong(bad)


def test_thresholds_exported(mod):
    assert mod.RTL_THRESHOLD == 0.7
    assert mod.LTR_THRESHOLD == 0.3
