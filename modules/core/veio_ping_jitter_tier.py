# -*- coding: utf-8 -*-
"""veio_ping_jitter_tier — تصنيف اهتزاز البينغ لنظام Veio.

جودة المكالمات الصوتية تتأثر بالاهتزاز (jitter) لا بالبينغ وحده؛
تصنف هذه الوحدة قيمة الاهتزاز إلى شريحة عربية، وتحسبه من عينات بينغ.

العقد:
1. ping_jitter_tier(jitter_ms) تستقبل عددًا غير سالب نهائي وتعيد الاسم:
   حتى 5 = "ممتاز"؛ حتى 20 = "جيد"؛ حتى 40 = "مقبول"؛ حتى 60 = "ضعيف"؛
   فوق 60 = "غير صالح للمكالمات".
2. الحدود شاملة من الأعلى: القيمة الحدية تنتمي للشريحة الأعلى.
3. jitter_spread(samples) تحسب الاهتزاز من عينات بينغ (قائمة/صف من رقمين
   فأكثر): متوسط الفروق المطلقة المتتالية، مقربًا إلى منزلتين عشريتين.
4. bool يُرفض رغم كونه int في بايثون؛ NaN وInfinity والسالب وغير العددي
   يُرفضان؛ أقل من عينتين يُرفض؛ كلها برسالة عربية عبر
   PingJitterTierError (فئة فرعية من ValueError).
5. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

import math

__all__ = ["PingJitterTierError", "jitter_spread", "ping_jitter_tier"]


class PingJitterTierError(ValueError):
    """خطأ في مدخلات تصنيف اهتزاز البينغ."""


def _validate_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PingJitterTierError(name + " يجب أن يكون عددًا.")
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        raise PingJitterTierError(name + " يجب أن يكون عددًا نهائيًا.")
    if value < 0:
        raise PingJitterTierError(name + " لا يقبل قيمًا سالبة.")


def ping_jitter_tier(jitter_ms):
    """اسم شريحة جودة المكالمة لقيمة اهتزاز بالمللي ثانية."""
    _validate_number(jitter_ms, "الاهتزاز")
    if jitter_ms <= 5:
        return "ممتاز"
    if jitter_ms <= 20:
        return "جيد"
    if jitter_ms <= 40:
        return "مقبول"
    if jitter_ms <= 60:
        return "ضعيف"
    return "غير صالح للمكالمات"


def jitter_spread(samples):
    """متوسط الفروق المطلقة المتتالية لعينات بينغ (رقمان فأكثر)."""
    if isinstance(samples, (list, tuple)):
        pass
    else:
        raise PingJitterTierError("العينات يجب أن تكون قائمة أو صفًا.")
    if len(samples) < 2:
        raise PingJitterTierError("العينات تحتاج رقمين فأكثر.")
    for s in samples:
        _validate_number(s, "العينة")
    diffs = [abs(samples[i + 1] - samples[i]) for i in range(len(samples) - 1)]
    return round(sum(diffs) / len(diffs), 2)
