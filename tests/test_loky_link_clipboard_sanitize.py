# -*- coding: utf-8 -*-
"""اختبارات تعقيم الحافظة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_clipboard_sanitize import (
    PasteSanitizeError,
    is_dangerous,
    line_count,
    safe_preview,
    sanitize_paste,
)


def test_secrets_masked():
    dirty = "رمزي: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9xz ونص عادي"
    out = sanitize_paste(dirty)
    assert "[محجوب]" in out
    assert "eyJ" not in out
    out2 = sanitize_paste("api_key=abcd1234 خط بعده")
    assert "abcd1234" not in out2
    assert "[محجوب]" in out2
    assert is_dangerous("password=hunter2") is True
    assert is_dangerous("نص سليم") is False


def test_private_key_blocked():
    pem = "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----"
    out = sanitize_paste(pem)
    assert "BEGIN" not in out
    assert "[محجوب]" in out


def test_control_chars_and_length():
    dirty = "أ\x00ب\x07ت\nث"
    out = sanitize_paste(dirty)
    assert "\x00" not in out and "\x07" not in out
    assert out == "أبت\nث"
    long_text = "س" * 5000
    assert len(sanitize_paste(long_text)) == 4000
    assert len(sanitize_paste(long_text, max_len=100)) == 100
    assert sanitize_paste(None) == ""
    assert sanitize_paste(42) == ""
    with pytest.raises(PasteSanitizeError):
        sanitize_paste("نص", max_len=10)
    with pytest.raises(PasteSanitizeError):
        sanitize_paste("نص", max_len=10_000)


def test_helpers():
    assert line_count("أ\nب\nج") == 3
    assert line_count("") == 0
    assert line_count("سطر واحد") == 1
    assert safe_preview("أ\nب\n\nج") == "أ ب ج"
    assert len(safe_preview("ط" * 200, width=50)) == 50
    assert safe_preview(None) == ""
