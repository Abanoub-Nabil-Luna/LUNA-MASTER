# -*- coding: utf-8 -*-
"""اختبارات تحليل الأرقام العربية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_number_parsing_rules_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_parsing_rules_ar", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_arabic_indic_digits(mod):
    assert mod.ArabicNumberParsingRules.parse_int("١٢٣") == 123
    assert mod.ArabicNumberParsingRules.parse_int("٠") == 0


def test_western_digits_accepted(mod):
    assert mod.ArabicNumberParsingRules.parse_int("123") == 123


def test_negative_number(mod):
    assert mod.ArabicNumberParsingRules.parse_int("-٤٥") == -45


def test_thousands_separator(mod):
    assert mod.ArabicNumberParsingRules.parse_int("١٬٢٣٤") == 1234
    assert mod.ArabicNumberParsingRules.parse_int("١٢٬٣٤٥٬٦٧٨") == 12345678


def test_thousands_misplacement_rejected(mod):
    for bad in ("١٢٣٬", "٬١٢٣", "١٢٬٣", "١٬٬٢٣٤"):
        with pytest.raises(mod.ParseError):
            mod.ArabicNumberParsingRules.parse_int(bad)


def test_parse_float_arabic_decimal(mod):
    assert mod.ArabicNumberParsingRules.parse_float("٣٫١٤") == pytest.approx(3.14)
    assert mod.ArabicNumberParsingRules.parse_float("-٠٫٥") == pytest.approx(-0.5)


def test_parse_float_western_decimal(mod):
    assert mod.ArabicNumberParsingRules.parse_float("2.5") == pytest.approx(2.5)


def test_float_validation(mod):
    for bad in ("٣٫", "٫١٤", "١٫٢٫٣", "abc", "", 42, None, "١٢ ٣"):
        with pytest.raises(mod.ParseError):
            mod.ArabicNumberParsingRules.parse_float(bad)


def test_int_validation(mod):
    for bad in ("١٫٥", "", "عدد", None, "١٢ ٣"):
        with pytest.raises(mod.ParseError):
            mod.ArabicNumberParsingRules.parse_int(bad)


def test_non_string_rejected(mod):
    with pytest.raises(mod.ParseError):
        mod.ArabicNumberParsingRules.parse_int(42)
    with pytest.raises(mod.ParseError):
        mod.ArabicNumberParsingRules.parse_float(None)


def test_digit_map_complete(mod):
    assert len(mod.ARABIC_DIGITS) == 10
    assert mod.ARABIC_DIGITS["٠"] == "0"
    assert mod.ARABIC_DIGITS["٩"] == "9"


def test_constants(mod):
    assert mod.THOUSANDS_SEP == "\u066c"
    assert mod.DECIMAL_SEP == "\u066b"
