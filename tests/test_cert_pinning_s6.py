# -*- coding: utf-8 -*-
"""اختبارات تثبيت شهادات TLS وCA الخاص — نظام #6.

تثبت: تطبيع البصمات، فحص البصمة fail-closed، فرض التحقق القياسي
(لا مسار تجاوز)، رفض http مع التثبيت، وبناء الـopener المثبت.
كلها بلا شبكة — الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
"""
from __future__ import annotations

import base64
import hashlib
import ssl
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import lok_web as lw  # noqa: E402  — التوجيه يعرض وحدة التنفيذ نفسها
from modules.core.providers.veio_cert_pinning import (  # noqa: E402
    CertificatePinError,
    PinnedHTTPSHandler,
    build_pinned_opener,
    verify_certificate_pin,
    _normalize_pin,
)


_DER = b"0\x82\x03\x34\x30\x82" + b"\xab" * 64  # بايتات DER اعتباطية للاختبار المنطقي
_HEX = hashlib.sha256(_DER).hexdigest()
_B64 = base64.b64encode(bytes.fromhex(_HEX)).decode("ascii")


def test_normalize_pin_accepts_supported_formats():
    assert _normalize_pin(_HEX) == _HEX
    assert _normalize_pin('sha256//' + _B64) == _HEX
    assert _normalize_pin(_B64) == _HEX
    assert _normalize_pin(':'.join(_HEX[i:i+2] for i in range(0, 64, 2))) == _HEX


def test_normalize_pin_rejects_garbage():
    for bad in ('', 'zz', 'abc', 'g' * 64, _HEX[:-1]):
        with pytest.raises(CertificatePinError):
            _normalize_pin(bad)


def test_verify_pin_matches_and_rejects():
    assert verify_certificate_pin(_DER, [_B64, _HEX]) == _HEX
    other = hashlib.sha256(b'different').hexdigest()
    with pytest.raises(CertificatePinError):
        verify_certificate_pin(_DER, [other])
    with pytest.raises(CertificatePinError):
        verify_certificate_pin(b"", [_HEX])
    with pytest.raises(CertificatePinError):
        verify_certificate_pin(_DER, [])


def test_handler_enforces_standard_verification_no_bypass():
    handler = PinnedHTTPSHandler({'api.example.com': [_HEX]})
    assert handler._context.check_hostname is True
    assert handler._context.verify_mode == ssl.CERT_REQUIRED
    with pytest.raises(CertificatePinError):
        PinnedHTTPSHandler({})
    with pytest.raises(CertificatePinError):
        PinnedHTTPSHandler({'api.example.com': []})


def test_build_pinned_opener_installs_handler():
    opener = build_pinned_opener({'api.example.com': [_HEX]})
    handlers = [h for h in opener.handlers if isinstance(h, PinnedHTTPSHandler)]
    assert len(handlers) == 1


def test_http_get_refuses_http_with_pins(monkeypatch):
    monkeypatch.setattr(lw, '_central_web_gate', lambda *a, **k: None)
    with pytest.raises(lw.WebError):
        lw.http_get('http://api.example.com/x', ssl_pins={'api.example.com': [_HEX]})