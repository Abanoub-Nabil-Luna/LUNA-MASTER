# -*- coding: utf-8 -*-
"""اختبارات أسطر الافتتاح الدعوية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_dua_opening_lines.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_dua_opening_lines", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_lines_constant(mod):
    assert mod.OPENING_LINES_COUNT == 5
    assert len(mod.OPENING_LINES) == 5


def test_first_line(mod):
    assert mod.opening_line(0) == mod.OPENING_LINES[0]


def test_last_line(mod):
    assert mod.opening_line(4) == mod.OPENING_LINES[4]


def test_all_indices_valid(mod):
    for i in range(mod.OPENING_LINES_COUNT):
        assert mod.opening_line(i) == mod.OPENING_LINES[i]


def test_lines_are_non_empty_strings(mod):
    for line in mod.OPENING_LINES:
        assert isinstance(line, str) and line != ""


def test_no_control_characters(mod):
    for line in mod.OPENING_LINES:
        assert all(ord(ch) >= 32 for ch in line)


def test_reject_negative_index(mod):
    with pytest.raises(mod.DuaLinesError):
        mod.opening_line(-1)


def test_reject_index_five(mod):
    with pytest.raises(mod.DuaLinesError):
        mod.opening_line(5)


def test_reject_bool_index(mod):
    with pytest.raises(mod.DuaLinesError):
        mod.opening_line(True)


def test_reject_float_index(mod):
    with pytest.raises(mod.DuaLinesError):
        mod.opening_line(2.0)


def test_reject_non_int(mod):
    with pytest.raises(mod.DuaLinesError):
        mod.opening_line("2")


def test_message_mentions_range(mod):
    with pytest.raises(mod.DuaLinesError) as excinfo:
        mod.opening_line(9)
    assert "المدى" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.DuaLinesError, ValueError)
