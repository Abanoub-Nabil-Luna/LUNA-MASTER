# -*- coding: utf-8 -*-
"""veio_signal_dbm_label — تسمية قوة الإشارة dBm لنظام Veio.

تُظهر لوحة Veio قوة الاتصال كعدد أشرطة ووصف عربي بدل قيمة dBm خام،
مثل "3/4 جيد جدًا" لقراءة -67.

العقد:
1. signal_bars(dbm) تستقبل عددًا صحيحًا وتعيد 0..4 عدد الأشرطة.
2. signal_dbm_label(dbm) تستقبل عددًا صحيحًا وتعيد سلسلة "n/4 <وصف عربي>".
3. النطاق المقبول: من -100 إلى -30 شاملًا؛ ما خارجه يرفع SignalDbmLabelError.
4. الشرائح: -55 فأعلى = 4 ممتاز؛ -67 إلى -56 = 3 جيد جدًا؛
   -75 إلى -68 = 2 جيد؛ -85 إلى -76 = 1 ضعيف؛ -100 إلى -86 = 0 منقطع تقريبًا.
5. حدود الشرائح شاملة من الأعلى: القيمة الحدية تنتمي للشريحة الأعلى.
6. bool يُرفض رغم كونه int في بايثون؛ غير الصحيح يُرفض؛ كلها برسالة عربية
   عبر SignalDbmLabelError (فئة فرعية من ValueError).
7. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

__all__ = ["SignalDbmLabelError", "signal_bars", "signal_dbm_label"]

_DBM_MIN = -100
_DBM_MAX = -30


class SignalDbmLabelError(ValueError):
    """خطأ في مدخلات تسمية قوة الإشارة."""


def _validate(dbm):
    if isinstance(dbm, bool) or not isinstance(dbm, int):
        raise SignalDbmLabelError("قيمة dBm يجب أن تكون عددًا صحيحًا.")
    if dbm < _DBM_MIN or dbm > _DBM_MAX:
        raise SignalDbmLabelError("قيمة dBm خارج النطاق المسموح.")


def signal_bars(dbm):
    """عدد الأشرطة 0..4 لقيمة dBm صحيحة داخل النطاق."""
    _validate(dbm)
    if dbm >= -55:
        return 4
    if dbm >= -67:
        return 3
    if dbm >= -75:
        return 2
    if dbm >= -85:
        return 1
    return 0


def signal_dbm_label(dbm):
    """تسمية مركّبة "n/4 <وصف>" لقيمة dBm صحيحة داخل النطاق."""
    bars = signal_bars(dbm)
    names = {
        4: "ممتاز",
        3: "جيد جدًا",
        2: "جيد",
        1: "ضعيف",
        0: "منقطع تقريبًا",
    }
    return "{0}/4 {1}".format(bars, names[bars])
