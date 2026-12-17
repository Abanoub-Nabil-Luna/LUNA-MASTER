# -*- coding: utf-8 -*-
"""اختبارات قراءة ترويسات المعدل (veio_rate_limit_headers) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_rate_limit_headers.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_rate_limit_headers", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_full_parse(mod):
    headers = {
        "X-RateLimit-Limit": "60",
        "X-RateLimit-Remaining": "59",
        "X-RateLimit-Reset": "120",
    }
    result = mod.parse_rate_limit(headers)
    assert result == {"limit": 60, "remaining": 59, "reset_seconds": 120}


def test_int_values(mod):
    headers = {"X-RateLimit-Limit": 60, "X-RateLimit-Remaining": 0}
    result = mod.parse_rate_limit(headers)
    assert result["limit"] == 60
    assert result["remaining"] == 0


def test_case_insensitive_keys(mod):
    headers = {"x-ratelimit-limit": "10", "X-RATELIMIT-REMAINING": "9"}
    result = mod.parse_rate_limit(headers)
    assert result["limit"] == 10
    assert result["remaining"] == 9


def test_missing_keys_none(mod):
    result = mod.parse_rate_limit({})
    assert result == {"limit": None, "remaining": None, "reset_seconds": None}


def test_partial_missing(mod):
    headers = {"X-RateLimit-Remaining": "5"}
    result = mod.parse_rate_limit(headers)
    assert result["remaining"] == 5
    assert result["limit"] is None


def test_result_keys(mod):
    result = mod.parse_rate_limit({})
    assert set(result.keys()) == {"limit", "remaining", "reset_seconds"}


def test_reject_non_dict(mod):
    with pytest.raises(mod.RateLimitHeadersError):
        mod.parse_rate_limit("ترويسات")


def test_reject_none(mod):
    with pytest.raises(mod.RateLimitHeadersError):
        mod.parse_rate_limit(None)


def test_reject_bool_value(mod):
    with pytest.raises(mod.RateLimitHeadersError):
        mod.parse_rate_limit({"X-RateLimit-Limit": True})


def test_reject_non_numeric_string(mod):
    with pytest.raises(mod.RateLimitHeadersError):
        mod.parse_rate_limit({"X-RateLimit-Limit": "كثير"})


def test_message_mentions_integer(mod):
    with pytest.raises(mod.RateLimitHeadersError) as excinfo:
        mod.parse_rate_limit({"X-RateLimit-Reset": "بعد قليل"})
    assert "عدد" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.RateLimitHeadersError, ValueError)
