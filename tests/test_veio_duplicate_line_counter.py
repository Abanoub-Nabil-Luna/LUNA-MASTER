# -*- coding: utf-8 -*-
"""اختبارات عدّ المكرر (veio_duplicate_line_counter) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_duplicate_line_counter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_duplicate_line_counter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_one_duplicate(mod):
    assert mod.count_duplicates(["أ", "ب", "أ"]) == {"أ": 2}


def test_no_duplicates(mod):
    assert mod.count_duplicates(["أ", "ب"]) == {}


def test_empty_list(mod):
    assert mod.count_duplicates([]) == {}


def test_two_duplicates(mod):
    result = mod.count_duplicates(["أ", "ب", "أ", "ب", "أ"])
    assert result == {"أ": 3, "ب": 2}


def test_strip_before_count(mod):
    assert mod.count_duplicates(["أ", "  أ  "]) == {"أ": 2}


def test_blank_lines_grouped(mod):
    result = mod.count_duplicates(["", "   ", ""])
    assert result == {"": 3}


def test_all_same(mod):
    assert mod.count_duplicates(["س", "س", "س"]) == {"س": 3}


def test_duplicates_only_reported(mod):
    result = mod.count_duplicates(["فريد", "مكرر", "مكرر"])
    assert "فريد" not in result
    assert result == {"مكرر": 2}


def test_order_first_occurrence(mod):
    result = mod.count_duplicates(["ثاني", "أول", "ثاني", "أول"])
    keys = list(result.keys())
    assert keys.index("ثاني") < keys.index("أول")


def test_reject_non_list(mod):
    with pytest.raises(mod.DuplicateLinesError):
        mod.count_duplicates("أسطر")


def test_reject_non_string_line(mod):
    with pytest.raises(mod.DuplicateLinesError):
        mod.count_duplicates(["أ", 5])


def test_error_is_value_error(mod):
    assert issubclass(mod.DuplicateLinesError, ValueError)
