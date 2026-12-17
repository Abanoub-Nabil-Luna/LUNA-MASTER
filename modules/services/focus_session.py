# -*- coding: utf-8 -*-
"""جلسات التركيز — منتقاة حرفيًا من main.py (المرحلة 3).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
3 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

import os

REQUIRED = (
    'FOCUS',
    'PARTIAL_FEATURES',
    'LOK',
)
_bound: dict = {}

FOCUS = None
PARTIAL_FEATURES = None
LOK = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'focus_session bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def start_focus_session(minutes=25, allow_reminders=False):
    session = FOCUS.start(PARTIAL_FEATURES.state, minutes, allow_reminders=allow_reminders)
    PARTIAL_FEATURES._save()
    try:
        LOK.audit('focus_mode_started', {
            'duration_minutes': session['duration_minutes'],
            'allow_reminders': bool(allow_reminders),
        })
    except Exception:
        pass
    return FOCUS.describe(PARTIAL_FEATURES.state)


def stop_focus_session():
    result = FOCUS.stop(PARTIAL_FEATURES.state)
    PARTIAL_FEATURES._save()
    try:
        LOK.audit('focus_mode_stopped', {'was_active': result['was_active']})
    except Exception:
        pass
    return 'تم إيقاف وضع التركيز.' if result['was_active'] else 'وضع التركيز متوقف بالفعل.'


def open_windows_focus_assist():
    if os.name != 'nt':
        return 'إعدادات Focus Assist متاحة على Windows فقط.'
    try:
        os.startfile('ms-settings:quiethours')
        return 'فتحت إعدادات Focus Assist في Windows. اختيار تشغيله أو إيقافه يظل بيدك.'
    except Exception as error:
        return 'تعذر فتح إعدادات Focus Assist: ' + type(error).__name__
