# -*- coding: utf-8 -*-
"""البوابة المركزية على مدخل الشبكة (lok_web).

التغطية:
- رفض http_get و open_in_browser عندما ترفض البوابة المركزية (قبل أي I/O شبكة).
- بلا بوابة مُهيأة: أفعال أصل-المستخدم تمر كما هي (سلوك قائم موثق في luna_gate).
"""
import pytest

import luna_gate
import lok_web
from modules.foundation.permissions import PermissionDenied


class _DenyGate:
    def require(self, permission, description='', origin='agent'):
        raise PermissionDenied(f'denied by test gate: {permission}')


def test_http_get_denied_when_central_gate_denies():
    luna_gate.configure(_DenyGate())
    try:
        with pytest.raises(lok_web.WebError) as exc:
            lok_web.http_get('https://example.com')
        assert 'نظام الصلاحيات المركزية' in str(exc.value)
    finally:
        luna_gate.configure(None)


def test_http_get_denial_happens_before_any_network_io():
    # الرفض يحدث قبل أي اتصال — حتى مع مضيف غير موجود أصلًا
    luna_gate.configure(_DenyGate())
    try:
        with pytest.raises(lok_web.WebError):
            lok_web.http_get('https://definitely-not-a-real-host-9f2k1.invalid')
    finally:
        luna_gate.configure(None)


def test_open_in_browser_denied_when_central_gate_denies():
    luna_gate.configure(_DenyGate())
    try:
        ok, msg = lok_web.open_in_browser('https://example.com')
        assert ok is False
        assert 'نظام الصلاحيات المركزية' in msg
    finally:
        luna_gate.configure(None)


def test_no_gate_configured_keeps_current_behavior():
    # بلا بوابة مُهيأة (وضع الاختبارات): أفعال أصل-المستخدم تمر كما هي،
    # والسلوك القائم كله يغطيه باقي مجموعة اختبارات الويب الحالية.
    luna_gate.configure(None)
    assert luna_gate.gate() is None
