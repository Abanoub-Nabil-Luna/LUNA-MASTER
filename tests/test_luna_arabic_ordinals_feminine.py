# -*- coding: utf-8 -*-
"""اختبارات الرتب الترتيبية المؤنثة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_arabic_ordinals_feminine.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_arabic_ordinals_feminine", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ten_ranks(mod):
    assert mod.FEMININE_MAX == 10
    assert len(mod.FEMININE_ORDINALS) == 10


def test_first(mod):
    assert mod.feminine_ordinal(1) == "الأولى"


def test_fifth(mod):
    assert mod.feminine_ordinal(5) == "الخامسة"


def test_tenth(mod):
    assert mod.feminine_ordinal(10) == "العاشرة"


def test_all_round_trip(mod):
    for n in range(1, 11):
        assert mod.feminine_ordinal(n) == mod.FEMININE_ORDINALS[n - 1]


def test_ranks_unique(mod):
    assert len(set(mod.FEMININE_ORDINALS)) == 10


def test_all_end_with_taa_marbuta(mod):
    for rank in mod.FEMININE_ORDINALS:
        assert rank.endswith("\u0629")


def test_reject_zero(mod):
    with pytest.raises(mod.FeminineOrdinalError):
        mod.feminine_ordinal(0)


def test_reject_eleven(mod):
    with pytest.raises(mod.FeminineOrdinalError):
        mod.feminine_ordinal(11)


def test_reject_bool(mod):
    with pytest.raises(mod.FeminineOrdinalError):
        mod.feminine_ordinal(True)


def test_reject_float(mod):
    with pytest.raises(mod.FeminineOrdinalError):
        mod.feminine_ordinal(3.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.FeminineOrdinalError, ValueError)
