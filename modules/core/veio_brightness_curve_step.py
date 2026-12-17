# -*- coding: utf-8 -*-
"""veio_brightness_curve_step — منحنى السطوع الإدراكي لنظام Veio.

منزلق السطوع الخطي (0..100) لا يطابق إدراك العين؛ تترجم هذه الوحدة
موضع المنزلق إلى خطوة إضاءة خلفية موزعة إدراكيًا بمنحنى تربيعي،
مع الدالة العكسية التقريبية.

العقد:
1. brightness_step(position, max_step=10) تستقبل موضعًا صحيحًا 0..100
   وتعيد خطوة صحيحة 0..max_step بقانون: round(max_step * (position/100)^2).
2. brightness_position(step, max_step=10) العكس التقريبي:
   round(100 * sqrt(step/max_step)) وتعيد 0..100.
3. حد بصدق: الدالتان عكستان تقريبيتان فقط؛ التقريب في الاتجاهين قد يفقد
   حالة أو أكثر، فلا يُضمن position(brightness_step(p)) == p لكل قيمة.
4. التقريب بأسلوب بايثون round (النصف للزوجي): round(2.5) == 2.
5. المدى: position 0..100؛ step 0..max_step؛ max_step عدد صحيح 1..255.
6. bool يُرفض رغم كونه int في بايثون؛ خارج المدى وغير الصحيح يُرفضان
   برسالة عربية عبر BrightnessCurveError (فئة فرعية من ValueError).
7. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

import math

__all__ = ["BrightnessCurveError", "brightness_position", "brightness_step"]


class BrightnessCurveError(ValueError):
    """خطأ في مدخلات منحنى السطوع."""


def _validate_max_step(max_step):
    if isinstance(max_step, bool) or not isinstance(max_step, int):
        raise BrightnessCurveError("أقصى خطوة يجب أن تكون عددًا صحيحًا.")
    if max_step < 1 or max_step > 255:
        raise BrightnessCurveError("أقصى خطوة يجب أن تكون بين 1 و255.")


def brightness_step(position, max_step=10):
    """خطوة الإضاءة الخلفية لموضع منزلق معطى بمنحنى تربيعي إدراكي."""
    if isinstance(position, bool) or not isinstance(position, int):
        raise BrightnessCurveError("الموضع يجب أن يكون عددًا صحيحًا.")
    if position < 0 or position > 100:
        raise BrightnessCurveError("الموضع يجب أن يكون بين 0 و100.")
    _validate_max_step(max_step)
    return int(round(max_step * ((position / 100) ** 2)))


def brightness_position(step, max_step=10):
    """الموضع التقريبي في المنزلق لخطوة إضاءة معطاة."""
    if isinstance(step, bool) or not isinstance(step, int):
        raise BrightnessCurveError("الخطوة يجب أن تكون عددًا صحيحًا.")
    _validate_max_step(max_step)
    if step < 0 or step > max_step:
        raise BrightnessCurveError("الخطوة خارج مدى الجهاز.")
    return int(round(100 * math.sqrt(step / max_step)))
