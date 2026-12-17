# -*- coding: utf-8 -*-
"""veio_thermal_throttle_tier — تصنيف الخنق الحراري لنظام Veio.

حرارة المعالج المرتفعة تقتضي خفض التردد تدريجيًا؛ تصنف هذه الوحدة
الحرارة إلى شريحة خنق وتحسب حد التردد الموصى به.

العقد:
1. thermal_tier(temp_c) تستقبل حرارة مئوية (int/float) من 0 إلى 120:
   حتى 60 = "طبيعي"؛ حتى 75 = "دافئ"؛ حتى 85 = "خانق جزئيًا"؛
   حتى 95 = "خانق بقوة"؛ فوق 95 = "خطر إيقاف".
2. الحدود شاملة من الأسفل: القيمة الحدية تنتمي للشريحة الأعلى حرارةً.
3. throttle_clock_limit(temp_c, base_clock_mhz) تعيد حد التردد:
   طبيعي/دافئ = الأساس كاملًا؛ خانق جزئيًا = 70% منه (مقربًا)؛
   خانق بقوة = 50%؛ خطر إيقاف = 0.
4. التردد الأساسي عدد صحيح من 100 إلى 10000 ميغاهرتز.
5. bool يُرفض رغم كونه int في بايثون؛ NaN وInfinity وخارج المدى وغير
   العددي يُرفضان برسالة عربية عبر ThermalThrottleError (فئة فرعية من ValueError).
6. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

import math

__all__ = ["ThermalThrottleError", "thermal_tier", "throttle_clock_limit"]


class ThermalThrottleError(ValueError):
    """خطأ في مدخلات تصنيف الخنق الحراري."""


def _validate_temp(temp_c):
    if isinstance(temp_c, bool) or not isinstance(temp_c, (int, float)):
        raise ThermalThrottleError("الحرارة يجب أن تكون عددًا.")
    if isinstance(temp_c, float) and (math.isnan(temp_c) or math.isinf(temp_c)):
        raise ThermalThrottleError("الحرارة يجب أن تكون عددًا نهائيًا.")
    if temp_c < 0 or temp_c > 120:
        raise ThermalThrottleError("الحرارة خارج المدى المسموح (0..120).")


def thermal_tier(temp_c):
    """اسم شريحة الخنق الحراري لحرارة معطاة بالدرجة المئوية."""
    _validate_temp(temp_c)
    if temp_c <= 60:
        return "طبيعي"
    if temp_c <= 75:
        return "دافئ"
    if temp_c <= 85:
        return "خانق جزئيًا"
    if temp_c <= 95:
        return "خانق بقوة"
    return "خطر إيقاف"


def throttle_clock_limit(temp_c, base_clock_mhz):
    """حد التردد الموصى به (ميغاهرتز) لحرارة وتردد أساس معينين."""
    _validate_temp(temp_c)
    if isinstance(base_clock_mhz, bool) or not isinstance(base_clock_mhz, int):
        raise ThermalThrottleError("التردد الأساسي يجب أن يكون عددًا صحيحًا.")
    if base_clock_mhz < 100 or base_clock_mhz > 10000:
        raise ThermalThrottleError("التردد الأساسي خارج المدى المسموح (100..10000).")
    if temp_c <= 75:
        return base_clock_mhz
    if temp_c <= 85:
        return int(round(base_clock_mhz * 0.7))
    if temp_c <= 95:
        return int(round(base_clock_mhz * 0.5))
    return 0
