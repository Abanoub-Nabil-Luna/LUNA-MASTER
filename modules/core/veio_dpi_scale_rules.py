# -*- coding: utf-8 -*-
"""وحدة VEIO — قواعد درجات تكبير العرض (veio_dpi_scale_rules).

تحصر معامل تكبير الواجهة في درجات مسموحة ثابتة وتعيد الأقرب، مع
قاعدة تعادل صريحة تُرجّح الأصغر، وتحويل المعامل إلى نسبة مئوية
صحيحة — حساب خالص بلا شاشة ولا نظام.

العقد:
- الدرجات المسموحة ثابتة في ALLOWED_SCALES من 1.0 إلى 3.0.
- المدخل عدد موجب > 0 و≤ 5؛ وما خارجه أو غير العددي (بما فيه
  المنطقية) مرفوض برسالة عربية.
- عند تساوي البُعدين عن درجتين تُرجَّح الدرجات الأصغر.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Tuple

__all__ = ["ScaleError", "ALLOWED_SCALES", "nearest_scale", "scale_percent"]


class ScaleError(ValueError):
    """خطأ درجات التكبير — الرسائل عربية للمستخدم."""


ALLOWED_SCALES: Tuple[float, ...] = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)

_MAX_INPUT = 5.0


def _require_factor(factor) -> None:
    """يفرض معاملًا عدديًا موجبًا داخل سقف الإدخال."""
    if isinstance(factor, bool) or not isinstance(factor, (int, float)):
        raise ScaleError("معامل التكبير يجب أن يكون عددًا، ووصل: " + type(factor).__name__)
    if factor <= 0 or factor > _MAX_INPUT:
        raise ScaleError("معامل التكبير يجب أن يكون بين أكبر من صفر و" + str(_MAX_INPUT) + "، ووصل: " + str(factor))


def nearest_scale(factor) -> float:
    """يعيد أقرب درجة مسموحة، والعادل يرجّح الأصغر.

    أمثلة:
    - 1.2 تعطي 1.25 و1.1 تعطي 1.0.
    - 1.875 بين 1.75 و2.0 بالتساوي فتعطي 1.75.

    العقد: الناتج عنصر من ALLOWED_SCALES دائمًا.
    """
    _require_factor(factor)
    best = ALLOWED_SCALES[0]
    best_distance = abs(float(factor) - best)
    for candidate in ALLOWED_SCALES[1:]:
        distance = abs(float(factor) - candidate)
        if distance < best_distance:
            best = candidate
            best_distance = distance
    return best


def scale_percent(factor) -> int:
    """يعيد النسبة المئوية الصحيحة للدرجة الأقرب.

    العقد: الناتج = أقرب درجة × 100 كعدد صحيح (125 مثلًا).
    """
    nearest = nearest_scale(factor)
    return int(nearest * 100)
