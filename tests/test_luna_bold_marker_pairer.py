# -*- coding: utf-8 -*-
"""اختبارات إقران علامات العريض (luna_bold_marker_pairer) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_bold_marker_pairer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_bold_marker_pairer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_marker_value(mod):
    assert mod.BOLD_MARKER == "**"


def test_balanced_simple(mod):
    assert mod.has_balanced_bold("**عريض**") is True


def test_unbalanced_open(mod):
    assert mod.has_balanced_bold("**عريض") is False


def test_unbalanced_close(mod):
    assert mod.has_balanced_bold("عريض**") is False


def test_no_markers_balanced(mod):
    assert mod.has_balanced_bold("نص عادي") is True


def test_empty_balanced(mod):
    assert mod.has_balanced_bold("") is True


def test_two_pairs_balanced(mod):
    assert mod.has_balanced_bold("**أ** و**ب**") is True


def test_three_markers_unbalanced(mod):
    assert mod.has_balanced_bold("**أ** و**") is False


def test_extract_single(mod):
    assert mod.extract_bold_segments("**أ**") == ["أ"]


def test_extract_two(mod):
    assert mod.extract_bold_segments("**أ** و**ب**") == ["أ", "ب"]


def test_extract_none(mod):
    assert mod.extract_bold_segments("نص عادي") == []


def test_extract_empty_segment_kept(mod):
    assert mod.extract_bold_segments("****") == [""]


def test_extract_unbalanced_raises(mod):
    with pytest.raises(mod.BoldPairerError):
        mod.extract_bold_segments("**أ")


def test_message_mentions_balance(mod):
    with pytest.raises(mod.BoldPairerError) as excinfo:
        mod.extract_bold_segments("**أ")
    assert "متوازنة" in str(excinfo.value)


def test_reject_non_string_balance(mod):
    with pytest.raises(mod.BoldPairerError):
        mod.has_balanced_bold(None)


def test_reject_non_string_extract(mod):
    with pytest.raises(mod.BoldPairerError):
        mod.extract_bold_segments(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BoldPairerError, ValueError)
