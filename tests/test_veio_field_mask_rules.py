# -*- coding: utf-8 -*-
"""اختبارات إخفاء الحقول (veio_field_mask_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_field_mask_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_field_mask_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_partial_mask_default(mod):
    assert mod.mask_value("secretkey") == "s•••••••y"


def test_custom_keep(mod):
    assert mod.mask_value("abcdefgh", 2, 2) == "ab••••gh"


def test_short_value_full_mask(mod):
    assert mod.mask_value("ab") == "••"
    assert mod.mask_value("a") == "•"


def test_overlap_treated_full(mod):
    assert mod.mask_value("abcd", 3, 3) == "••••"


def test_empty_value(mod):
    assert mod.mask_value("") == ""


def test_length_preserved(mod):
    result = mod.mask_value("قيمة سرية طويلة")
    assert len(result) == len("قيمة سرية طويلة")


def test_custom_mask_char(mod):
    assert mod.mask_value("secret", 1, 1, "*") == "s****t"


def test_email_basic(mod):
    assert mod.mask_email("user@example.com") == "u•••@example.com"


def test_email_single_char_local(mod):
    assert mod.mask_email("a@b.co") == "a@b.co"


def test_email_domain_visible(mod):
    result = mod.mask_email("longlocal@domain.org")
    assert result.endswith("@domain.org")


def test_mask_secret_full(mod):
    assert mod.mask_secret("abc") == "•••"
    assert mod.mask_secret("a") == "•"


def test_reject_email_without_at(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_email("user.example.com")


def test_reject_email_double_at(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_email("a@@b.com")


def test_reject_email_empty_local(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_email("@domain.com")


def test_reject_email_empty_domain(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_email("user@")


def test_reject_negative_keep(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_value("abcd", -1, 1)


def test_reject_bool_keep(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_value("abcd", True, 1)


def test_reject_multichar_mask(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_value("abcd", 1, 1, "••")


def test_reject_non_string(mod):
    with pytest.raises(mod.MaskError):
        mod.mask_value(123)
    with pytest.raises(mod.MaskError):
        mod.mask_email(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.MaskError, ValueError)
