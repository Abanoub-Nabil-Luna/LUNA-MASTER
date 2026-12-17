# -*- coding: utf-8 -*-
"""اختبارات الرتب الترتيبية العربية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_number_to_ordinal_rank.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_to_ordinal_rank", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_twenty_ranks(mod):
    assert mod.ORDINAL_MAX == 20
    assert len(mod.ORDINAL_RANKS) == 20


def test_first(mod):
    assert mod.ordinal_rank(1) == "الأول"


def test_second(mod):
    assert mod.ordinal_rank(2) == "الثاني"


def test_tenth(mod):
    assert mod.ordinal_rank(10) == "العاشر"


def test_eleventh(mod):
    assert mod.ordinal_rank(11) == "الحادي عشر"


def test_twentieth(mod):
    assert mod.ordinal_rank(20) == "العشرون"


def test_all_rounds_valid(mod):
    for n in range(1, 21):
        assert mod.ordinal_rank(n) == mod.ORDINAL_RANKS[n - 1]


def test_ranks_unique(mod):
    assert len(set(mod.ORDINAL_RANKS)) == 20


def test_reject_zero(mod):
    with pytest.raises(mod.OrdinalRankError):
        mod.ordinal_rank(0)


def test_reject_above_twenty(mod):
    with pytest.raises(mod.OrdinalRankError):
        mod.ordinal_rank(21)


def test_reject_negative(mod):
    with pytest.raises(mod.OrdinalRankError):
        mod.ordinal_rank(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.OrdinalRankError):
        mod.ordinal_rank(True)


def test_reject_float(mod):
    with pytest.raises(mod.OrdinalRankError):
        mod.ordinal_rank(3.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.OrdinalRankError, ValueError)
