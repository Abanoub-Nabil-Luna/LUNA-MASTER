# -*- coding: utf-8 -*-
"""اختبارات متحقق أزواج الاقتباس — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_quoted_pair_validator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_quoted_pair_validator", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_balanced_single(mod):
    report = mod.quote_pair_report("قال: \u00abمرحبًا\u00bb")
    assert report["ok"] is True
    assert (report["opens"], report["closes"], report["unbalanced"]) == (1, 1, 0)


def test_empty_text_ok(mod):
    report = mod.quote_pair_report("")
    assert report["ok"] is True
    assert report["opens"] == 0 and report["closes"] == 0


def test_nested_ok(mod):
    report = mod.quote_pair_report("\u00ab\u00abداخلي\u00bb\u00bb")
    assert report["ok"] is True
    assert report["opens"] == 2 and report["closes"] == 2


def test_close_first_unbalanced(mod):
    report = mod.quote_pair_report("نص \u00bb ثم \u00ab")
    assert report["ok"] is False
    assert report["unbalanced"] >= 1


def test_open_only_unbalanced(mod):
    report = mod.quote_pair_report("\u00abغير مغلق")
    assert report["ok"] is False
    assert report["unbalanced"] == 1


def test_no_quotes_ok(mod):
    assert mod.quote_pair_report("نص عادي بلا اقتباس")["ok"] is True


def test_result_keys_fixed(mod):
    report = mod.quote_pair_report("نص")
    assert set(report.keys()) == {"ok", "opens", "closes", "unbalanced"}


def test_reject_non_str(mod):
    with pytest.raises(mod.QuotePairError):
        mod.quote_pair_report(123)


def test_reject_none(mod):
    with pytest.raises(mod.QuotePairError):
        mod.quote_pair_report(None)


def test_reject_bool(mod):
    with pytest.raises(mod.QuotePairError):
        mod.quote_pair_report(True)


def test_message_mentions_text(mod):
    with pytest.raises(mod.QuotePairError) as excinfo:
        mod.quote_pair_report(1.5)
    assert "نص" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.QuotePairError, ValueError)
