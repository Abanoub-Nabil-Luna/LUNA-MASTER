# -*- coding: utf-8 -*-
"""اختبارات قواعد تحليل المنطقيات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_boolean_parsing_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_boolean_parsing_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_truthy_words(mod):
    parse = mod.BooleanParsingRules.parse
    for word in ("نعم", "صح", "TRUE", "On", "1", "صحيح"):
        assert parse(word)["value"] is True


def test_falsy_words(mod):
    parse = mod.BooleanParsingRules.parse
    for word in ("لا", "خطأ", "FALSE", "Off", "0"):
        assert parse(word)["value"] is False


def test_whitespace_and_case_tolerated(mod):
    result = mod.BooleanParsingRules.parse("  نعم  ")
    assert result["value"] is True


def test_strict_rejects_unknown(mod):
    for bad in ("ربما", "", "yes please", "٢"):
        with pytest.raises(mod.BoolError):
            mod.BooleanParsingRules.parse(bad)


def test_lenient_returns_none(mod):
    result = mod.BooleanParsingRules.parse("ربما", strict=False)
    assert result == {"value": None, "matched": None}


def test_non_string_always_rejected(mod):
    parse = mod.BooleanParsingRules.parse
    for bad in (1, 0, True, None, ["نعم"]):
        with pytest.raises(mod.BoolError):
            parse(bad)


def test_parse_or_default(mod):
    parse = mod.BooleanParsingRules.parse_or_default
    assert parse("نعم", False) == {"value": True, "matched": "نعم", "defaulted": False}
    assert parse("غامض", True) == {"value": True, "matched": None, "defaulted": True}
    assert parse("لا", True)["value"] is False


def test_default_must_be_bool(mod):
    with pytest.raises(mod.BoolError):
        mod.BooleanParsingRules.parse_or_default("غامض", 1)


def test_strict_flag_validation(mod):
    with pytest.raises(mod.BoolError):
        mod.BooleanParsingRules.parse("نعم", strict="نعم")


def test_sets_disjoint(mod):
    assert not (mod.TRUTHY & mod.FALSY)
