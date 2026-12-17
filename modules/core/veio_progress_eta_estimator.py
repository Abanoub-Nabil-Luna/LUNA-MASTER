# -*- coding: utf-8 -*-
"""وحدة VEIO — مُقدّر الوقت المتبقي للتقدم (veio_progress_eta_estimator).

يقدّر الوقت المتبقي من معدل إنجاز ثابت مُمرَّر صراحة — بلا ساعة
ولا شبكة: كل المدخلات أرقام صريحة، والمخرج عدد ثوانٍ صحيح.

العقد:
- التقدم نسبة بين 0 و100؛ والمعدل وحدات لكل ثانية موجب.
- تقدير التقدم المتبقي: نسبة 0 تعطي 0 ثانية؛ ونسبة 100 تعطي 0؛
  وما بينهما = المتبقي ÷ المعدل، مقرّبًا لأعلى (سقف).
- المعدل صفر أو سالب مرفوض دائمًا، والمتقدم ≥ 100 مع معدل موجب
  يعطي 0 بلا رفض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

import math

from typing import Dict

__all__ = ["EtaError", "estimate_eta", "eta_label"]


class EtaError(ValueError):
    """خطأ تقدير الوقت المتبقي — الرسائل عربية للمستخدم."""


def _require_number(value, name: str) -> None:
    """يفرض عددًا حقيقيًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EtaError(name + " يجب أن يكون عددًا، ووصل: " + type(value).__name__)


def estimate_eta(percent: float, rate_per_second: float) -> Dict[str, float]:
    """يقدّر الثواني المتبقية لنهاية المهمة.

    أمثلة:
    - (50, 10) تعطي 5 ثوانٍ، و(0, 4) تعطي 25، و(100, 3) تعطي 0.

    العقد: النسبة خارج [0, 100] مرفوضة؛ والمعدل موجب حصرًا؛
    والتقريب سقف دائمًا.
    """
    _require_number(percent, "النسبة")
    _require_number(rate_per_second, "المعدل")
    if percent < 0 or percent > 100:
        raise EtaError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    if rate_per_second <= 0:
        raise EtaError("المعدل يجب أن يكون موجبًا")
    remaining = max(0.0, 100.0 - float(percent))
    seconds = math.ceil(remaining / float(rate_per_second)) if remaining > 0 else 0
    return {"remaining_percent": remaining, "rate": rate_per_second, "seconds": seconds}


def eta_label(seconds: int) -> str:
    """يكوّن وصفًا عربيًا للوقت المتبقي.

    أمثلة:
    - 0 تعطي "انتهى"، و45 تعطي "45 ثانية"، و90 تعطي "دقيقتان".

    العقد: الثواني عدد صحيح غير سالب؛ والصياغة حتمية من الجدول.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise EtaError("الثواني يجب أن يكون عددًا صحيحًا")
    if seconds < 0:
        raise EtaError("الثواني لا يمكن أن تكون سالبة")
    if seconds == 0:
        return "انتهى"
    if seconds < 60:
        return str(seconds) + " ثانية"
    minutes = seconds // 60
    if minutes == 1:
        return "دقيقة"
    if minutes == 2:
        return "دقيقتان"
    if minutes <= 10:
        return str(minutes) + " دقائق"
    return str(minutes) + " دقيقة"
