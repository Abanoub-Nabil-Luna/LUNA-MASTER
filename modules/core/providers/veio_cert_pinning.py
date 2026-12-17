# -*- coding: utf-8 -*-
"""تثبيت شهادات TLS (certificate pinning) وCA خاص مملوك للمستخدم — نظام #6.

البند من سجل التدقيق: «Certificate pinning أو CA خاص مملوك للمستخدم؛
لا يوجد تجاوز للتحقق من الشهادات».

القواعد الصارمة:
- fail-closed: بلا بصمات صالحة لا يُبنى opener مثبت أصلًا، وأي عدم
  تطابق أو شهادة غائبة يقطع الاتصال فورًا.
- بلا خيار تجاوز: لا توجد معلمة أو مسار يتخطى التحقق — السياق يُفرض
  دائمًا بـ check_hostname=True وverify_mode=CERT_REQUIRED، والبصمة
  تُفحص بعد المصافحة قبل أي بيانات.
- CA خاص: ca_file (شهادة جذر يملكها المستخدم) يُبنى منه السياق مع بقاء
  تحقق المضيف مفعلًا.
- بصمات SHA-256 لشهادة الورقة (leaf) بصيغة hex64 أو base64 أو
  sha256//... (RFC 7469)؛ إعادة التوجيه لمضيف آخر تفشل بلا تثبيت له.
- طبقة نقية فوق urllib/ssl القياسية — بلا مكتبات خارجية.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import ssl
import urllib.request
from http.client import HTTPSConnection
from typing import Iterable, Mapping


class CertificatePinError(RuntimeError):
    """فشل تثبيت الشهادة أو إعداد غير صالح — الاتصال يُرفض دائمًا."""


_HEX_DIGITS = frozenset("0123456789abcdef")
_PIN_HEX_LEN = 64  # SHA-256 = 32 بايت = 64 محرف hex


def _normalize_pin(value: str) -> str:
    """يوحد بصمة التثبيت إلى hex64 — يرفض أي صيغة أخرى بلا صمت."""
    text = str(value).strip().lower()
    if text.startswith('sha256//'):
        text = text[len('sha256//'):]
    text = text.replace(':', '').replace(' ', '')
    if not text:
        raise CertificatePinError('بصمة تثبيت فارغة.')
    if len(text) == _PIN_HEX_LEN and all(c in _HEX_DIGITS for c in text):
        return text
    try:
        raw = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise CertificatePinError('بصمة تثبيت غير صالحة: الصيغة hex64 أو base64 أو sha256//.') from None
    if len(raw) != 32:
        raise CertificatePinError('بصمة التثبيت ليست SHA-256 (32 بايت).')
    return raw.hex()


def verify_certificate_pin(der_certificate: bytes, pins: Iterable[str]) -> str:
    """يحسب SHA-256 لشهادة الورقة ويقارنه بالقائمة — يرفع عند أي عدم تطابق.

    يعيد البصمة السداسية العشرية عند النجاح فقط؛ لا مسار نجاح صامت هنا.
    """
    if not der_certificate:
        raise CertificatePinError('لا توجد شهادة نظير للتحقق.')
    normalized = tuple(_normalize_pin(pin) for pin in pins)
    if not normalized:
        raise CertificatePinError('قائمة تثبيت فارغة — التثبيت يتطلب بصمة واحدة على الأقل.')
    fingerprint = hashlib.sha256(bytes(der_certificate)).hexdigest()
    if fingerprint not in normalized:
        raise CertificatePinError('بصمة شهادة الخادم لا تطابق أي تثبيت مسموح — قطع الاتصال.')
    return fingerprint


class PinnedHTTPSConnection(HTTPSConnection):
    """اتصال HTTPS يفحص بصمة الشهادة بعد المصافحة وقبل أي بيانات."""

    host_pins: Mapping[str, tuple[str, ...]] = {}

    def connect(self):
        super().connect()
        if self.sock is None:
            raise CertificatePinError('لم يُفتح مقبس آمن.')
        der = self.sock.getpeercert(binary_form=True)
        if not der:
            raise CertificatePinError('لم تُقدَّم شهادة الخادم — قطع الاتصال.')
        pins = self.host_pins.get(str(self.host).lower(), ())
        if not pins:
            raise CertificatePinError(f'لا توجد تثبيتات مسجلة للمضيف: {self.host}')
        verify_certificate_pin(der, pins)


class PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    """معالج HTTPS مثبت: نفس تحقق السياق + فحص البصمة لكل مضيف."""

    def __init__(self, host_pins: Mapping[str, Iterable[str]], ca_file: str | None = None):
        if not host_pins:
            raise CertificatePinError('التثبيت يتطلب مضيفًا واحدًا على الأقل مع بصمة.')
        normalized = {}
        for host, pins in dict(host_pins).items():
            cleaned = tuple(_normalize_pin(pin) for pin in pins)
            if cleaned:
                normalized[str(host).strip().lower()] = cleaned
        if not normalized:
            raise CertificatePinError('لا توجد بصمات صالحة بعد التطبيع.')
        self._host_pins = normalized
        context = ssl.create_default_context(cafile=ca_file)
        # فرض التحقق القياسي صراحة: لا مسار لتجاوزه من أي متصل.
        context.check_hostname = True
        context.verify_mode = ssl.CERT_REQUIRED
        super().__init__(context=context)

    def https_open(self, req):
        host = str(req.host).strip().lower()
        if host not in self._host_pins:
            raise CertificatePinError(f'لا توجد تثبيتات مسجلة للمضيف: {host}')

        def factory(host_, **kwargs):
            conn = PinnedHTTPSConnection(host_, **kwargs)
            conn.host_pins = self._host_pins
            return conn

        return self.do_open(factory, req, context=self._context)


def build_pinned_opener(host_pins: Mapping[str, Iterable[str]],
                        ca_file: str | None = None) -> urllib.request.OpenerDirector:
    """يبني opener مثبتًا fail-closed — يفشل الإعداد الفاسد قبل أي اتصال."""
    handler = PinnedHTTPSHandler(host_pins, ca_file=ca_file)
    return urllib.request.build_opener(handler)


__all__ = [
    "CertificatePinError",
    "PinnedHTTPSConnection",
    "PinnedHTTPSHandler",
    "build_pinned_opener",
    "verify_certificate_pin",
]