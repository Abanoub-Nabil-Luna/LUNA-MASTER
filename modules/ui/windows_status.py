# -*- coding: utf-8 -*-
"""حالة نوافذ Windows للإعدادات — منتقاة حرفيًا من main.py (المرحلة 3، دفعة 25).

عقد ربط صارم بنمط الدفعات السابقة: `bind(**services)` يقبل
5 أسماء لا غير (فتبقى أجسام الدوال حرفية بلا أي تعديل) ويرفض
الناقص والزائد. كل الأسماء المربوطة تُقرأ وقت تنفيذ الدوال لا وقت التثبيت،
والربط في main قبل `app.exec()` — مكافئ لنطاق main السابق.
"""
from __future__ import annotations

import json

from modules.ui.i18n import active_language, translate_block, translate_text

REQUIRED = (
    'CAPABILITIES',
    'LOK',
    'PARTIAL_FEATURES',
)
_bound: dict = {}

CAPABILITIES = None
LOK = None
PARTIAL_FEATURES = None

def bind(**services) -> None:
    """يربط خدمات الوحدة بالأسماء الأصلية — يرفض الناقص والزائد (fail-closed)."""
    missing = [name for name in REQUIRED if name not in services]
    extra = [name for name in services if name not in REQUIRED]
    if missing or extra:
        raise TypeError(f'windows_status bind: missing={missing} extra={extra}')
    for name, value in services.items():
        globals()[name] = value
    _bound.update(services)


def bound() -> dict:
    """أسماء الخدمات المربوطة فعليًا (للحراسة والاختبارات)."""
    return dict(_bound)


def _list_windows_for_settings():
    allowed, _detail = _windows_ui_status_for_settings()
    if not allowed:
        return translate_text('الفحص غير متاح. تحقق من Windows وpywinauto والموافقة المحلية ومهارة فهم الشاشة.', active_language())
    from loky_windows_native import list_windows as _list_windows
    rows = _list_windows()
    # Keep the machine-readable Windows UIA schema stable across UI languages.
    safe_rows = [
        {'العنوان': str(row.get('title', ''))[:140],
         'نوع النافذة': str(row.get('control_type', ''))[:40]}
        for row in rows[:25]
    ]
    return json.dumps({'count': len(safe_rows), 'windows': safe_rows}, ensure_ascii=False, indent=2) if safe_rows else translate_text('لا توجد نوافذ مرئية.', active_language())


def _windows_ui_status_for_settings():
    try:
        from loky_windows_native import is_available as _is_uia_available
        ready, reason = _is_uia_available()
    except Exception as error:
        ready, reason = False, 'تعذر تحميل Windows UIA: ' + type(error).__name__
    consent = bool(PARTIAL_FEATURES.state.get('screen_local_view_enabled', False))
    skill = bool(CAPABILITIES.enabled('screen_understanding'))
    privacy_ok = PARTIAL_FEATURES.state.get('privacy_mode') != 'private'
    allowed = bool(ready and consent and skill and privacy_ok and not LOK.emergency_stopped)
    detail = translate_block(
        ('UI Automation جاهز.' if ready else str(reason))
        + f"\nالسماح المحلي: {'مفعّل' if consent else 'متوقف'}"
        + f" · مهارة فهم الشاشة: {'مفعّلة' if skill else 'متوقفة'}"
        + f" · الخصوصية: {'مسموح' if privacy_ok else 'وضع خاص'}"
        + f" · إيقاف الطوارئ: {'مفعّل' if LOK.emergency_stopped else 'متوقف'}",
        active_language(),
    )
    return allowed, detail
