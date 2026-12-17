# -*- coding: utf-8 -*-
"""اختبارات سياسة حجب البيانات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_redaction_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_redaction_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_email_redacted_with_count(mod):
    result = mod.redact_text("راسلني على user@site.com للتفاصيل")
    assert "user@site.com" not in result.text
    assert "[محجوب]" in result.text
    assert result.counts["email"] == 1 and result.total == 1


def test_multiple_emails(mod):
    result = mod.redact_text("أ@x.com و ب@y.org")
    assert result.counts["email"] == 2
    assert "@" not in result.text


def test_phone_redacted(mod):
    for phone in ("0512345678", "+966 50 123 4567", "0112345678"):
        result = mod.redact_text("اتصل بـ " + phone)
        assert phone not in result.text, phone
        assert result.counts["phone"] >= 1, phone


def test_card_number_redacted(mod):
    # 4111111111111111 رقم Luhn صحيح
    result = mod.redact_text("بطاقة 4111111111111111 منتهية")
    assert "4111111111111111" not in result.text
    assert result.counts["card"] == 1


def test_card_with_spaces_redacted(mod):
    result = mod.redact_text("بطاقة 4111 1111 1111 1111 للدفع")
    assert "1111 1111" not in result.text
    assert result.counts["card"] == 1


def test_api_key_redacted(mod):
    for key in ("sk-abcdefghijklmnopqrst", "api_abcdefghijklmnopqrstuvwxyz"):
        result = mod.redact_text("المفتاح " + key + " سري")
        assert key not in result.text, key
        assert result.counts["key"] >= 1, key


def test_clean_text_untouched(mod):
    text = "تقرير عادي بلا أي بيانات حساسة رقم 42"
    result = mod.redact_text(text)
    assert result.text == text and result.total == 0


def test_counts_accumulate_across_types(mod):
    result = mod.redact_text("ايميل a@b.co وهاتف 0501234567")
    assert result.counts["email"] == 1 and result.counts["phone"] >= 1
    assert result.total >= 2


def test_non_string_rejected(mod):
    for bad in (42, None, [1]):
        with pytest.raises(ValueError):
            mod.redact_text(bad)


def test_result_shape(mod):
    payload = mod.redact_text("نص").to_dict()
    assert set(payload) == {"text", "counts", "total"}
    assert payload["counts"] == {"email": 0, "phone": 0, "card": 0, "key": 0}


def test_deterministic(mod):
    text = "ايميل x@y.z وهاتف 0500000000"
    assert mod.redact_text(text).text == mod.redact_text(text).text
