# -*- coding: utf-8 -*-
"""اختبارات موحّد علامة الحذف — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_ellipsis_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_ellipsis_normalizer", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_dots_replaced(mod):
    assert mod.normalize_ellipsis("انتظر...") == "انتظر\u2026"


def test_five_dots_one_mark(mod):
    assert mod.normalize_ellipsis("انتظر.....") == "انتظر\u2026"


def test_single_dot_kept(mod):
    assert mod.normalize_ellipsis("نهاية.") == "نهاية."


def test_two_dots_kept(mod):
    assert mod.normalize_ellipsis("شبه نهاية..") == "شبه نهاية.."


def test_existing_ellipsis_kept(mod):
    assert mod.normalize_ellipsis("جاهز\u2026") == "جاهز\u2026"


def test_no_dots_unchanged(mod):
    assert mod.normalize_ellipsis("نص عادي") == "نص عادي"


def test_empty_unchanged(mod):
    assert mod.normalize_ellipsis("") == ""


def test_multiple_runs_all_replaced(mod):
    assert mod.normalize_ellipsis("أ... ب....") == "أ\u2026 ب\u2026"


def test_no_long_runs_in_result(mod):
    out = mod.normalize_ellipsis("أ...... ب...")
    assert "..." not in out


def test_mixed_sentence(mod):
    out = mod.normalize_ellipsis("انتهى. ثم... انتهى")
    assert out == "انتهى. ثم\u2026 انتهى"


def test_reject_non_str(mod):
    with pytest.raises(mod.EllipsisError):
        mod.normalize_ellipsis(3)


def test_reject_none(mod):
    with pytest.raises(mod.EllipsisError):
        mod.normalize_ellipsis(None)


def test_reject_bool(mod):
    with pytest.raises(mod.EllipsisError):
        mod.normalize_ellipsis(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.EllipsisError, ValueError)
