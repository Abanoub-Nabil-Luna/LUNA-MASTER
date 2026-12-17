# -*- coding: utf-8 -*-
"""luna_zero_pad_time — حشو الأصفار للوقت والأرقام لنظام LUNA.

تُعرض الساعة والتاريخ في شريط الحالة بأرقام ثابتة العرض (09:05 لا 9:5)،
وتوفر هذه الوحدة الحشو الموحد وتكوين نص الوقت من مكوناته.

العقد:
1. zero_pad(value, width=2) تستقبل عددًا صحيحًا غير سالب وعرضًا من 1 إلى 6
   وتعيد سلسلة مبطنة بأصفار من اليسار؛ إن طال الرقم عن العرض يُعاد كاملًا.
2. zero_pad_time(hours, minutes, seconds=None) تستقبل مكونات وقت صحيحة
   وتعيد "HH:MM" أو "HH:MM:SS" حسب وجود الثواني.
3. المدى المقبول: ساعات 0..23، دقائق 0..59، ثوانٍ 0..59؛ ما خارجه يرفع.
4. bool يُرفض رغم كونه int في بايثون؛ غير الصحيح والسالب والعرض الخاطئ
   يُرفض؛ كلها برسالة عربية عبر ZeroPadTimeError (فئة فرعية من ValueError).
5. الدوال نقية: لا حالة خارجية ولا طباعة ولا قراءة ساعة النظام.
"""

from __future__ import annotations

__all__ = ["ZeroPadTimeError", "zero_pad", "zero_pad_time"]

_MIN_WIDTH = 1
_MAX_WIDTH = 6


class ZeroPadTimeError(ValueError):
    """خطأ في مدخلات حشو الأصفار للوقت."""


def zero_pad(value, width=2):
    """تليين رقم صحيح غير سالب بعرض ثابت بأسطر أصفار يسارية."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ZeroPadTimeError("القيمة يجب أن تكون عددًا صحيحًا.")
    if value < 0:
        raise ZeroPadTimeError("القيمة لا تقبل قيمًا سالبة.")
    if isinstance(width, bool) or not isinstance(width, int):
        raise ZeroPadTimeError("العرض يجب أن يكون عددًا صحيحًا.")
    if width < _MIN_WIDTH or width > _MAX_WIDTH:
        raise ZeroPadTimeError("العرض يجب أن يكون بين 1 و6.")
    return str(value).zfill(width)


def zero_pad_time(hours, minutes, seconds=None):
    """تكوين نص وقت مبطّن "HH:MM" أو "HH:MM:SS" من مكونات صحيحة."""
    for name, val, hi in (("ساعات", hours, 23), ("دقائق", minutes, 59)):
        if isinstance(val, bool) or not isinstance(val, int):
            raise ZeroPadTimeError(name + " يجب أن تكون عددًا صحيحًا.")
        if val < 0 or val > hi:
            raise ZeroPadTimeError(name + " خارج المدى المسموح.")
    if seconds is not None:
        if isinstance(seconds, bool) or not isinstance(seconds, int):
            raise ZeroPadTimeError("الثواني يجب أن تكون عددًا صحيحًا.")
        if seconds < 0 or seconds > 59:
            raise ZeroPadTimeError("الثواني خارج المدى المسموح.")
    hh = zero_pad(hours, 2)
    mm = zero_pad(minutes, 2)
    if seconds is None:
        return hh + ":" + mm
    return hh + ":" + mm + ":" + zero_pad(seconds, 2)
