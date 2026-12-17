# -*- coding: utf-8 -*-
"""اختبارات تحليل النسخة (luna_version_tuple_parse) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_version_tuple_parse.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_version_tuple_parse", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_parts(mod):
    assert mod.parse_version("1.2.10") == (1, 2, 10)


def test_single_part(mod):
    assert mod.parse_version("5") == (5,)


def test_two_parts(mod):
    assert mod.parse_version("1.0") == (1, 0)


def test_zero_padded_ignored(mod):
    assert mod.parse_version("1.02") == (1, 2)


def test_all_zeros(mod):
    assert mod.parse_version("0.0.0") == (0, 0, 0)


def test_natural_comparison(mod):
    assert mod.parse_version("1.10") > mod.parse_version("1.2")


def test_spaces_stripped(mod):
    assert mod.parse_version("  1.2.3  ") == (1, 2, 3)


def test_reject_empty(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("")


def test_reject_spaces_only(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("   ")


def test_reject_letter_part(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("1.x")


def test_reject_prefix(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("v1.2")


def test_reject_empty_segment(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("1..2")


def test_reject_four_parts(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version("1.2.3.4")


def test_message_mentions_numeric(mod):
    with pytest.raises(mod.VersionParseError) as excinfo:
        mod.parse_version("1.ب")
    assert "غير رقمي" in str(excinfo.value)


def test_reject_non_string(mod):
    with pytest.raises(mod.VersionParseError):
        mod.parse_version(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.VersionParseError, ValueError)
