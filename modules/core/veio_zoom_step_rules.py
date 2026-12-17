# -*- coding: utf-8 -*-
"""وحدة VEIO — قواعد درجات التكبير التدريجي (veio_zoom_step_rules).

درجات تكبير ثابتة للواجهة مع تقدّم وتراجع خطوي محدود بالحدود،
وحصر أي معامل داخل النطاق — حساب خالص بلا واجهة.

العقد:
- الدرجات ثابتة في ZOOM_LEVELS من 0.25 إلى 4.0.
- التقدم/التراجع بعدد خطوات صحيح ≥ 1، ويُحصر عند أول/آخر درجة.
- الحصر (clamp) يضبط الحدود فقط ولا يلمس القيم الوسطية.
- index_of يقبل الدرجة المطابقة تامًا فقط؛ وغير المطابقة مرفوضة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Tuple

__all__ = ["ZoomError", "ZOOM_LEVELS", "step_in", "step_out", "clamp_zoom", "index_of"]


class ZoomError(ValueError):
    """خطأ درجات التكبير — الرسائل عربية للمستخدم."""


ZOOM_LEVELS: Tuple[float, ...] = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0)


def _require_factor(factor) -> None:
    """يفرض معاملًا عدديًا دون منطقية."""
    if isinstance(factor, bool) or not isinstance(factor, (int, float)):
        raise ZoomError("معامل التكبير يجب أن يكون عددًا، ووصل: " + type(factor).__name__)


def _require_steps(steps) -> None:
    """يفرض عدد خطوات صحيحًا 1 على الأقل."""
    if not isinstance(steps, int) or isinstance(steps, bool):
        raise ZoomError("عدد الخطوات يجب أن يكون عددًا صحيحًا")
    if steps < 1:
        raise ZoomError("عدد الخطوات يجب أن يكون 1 على الأقل، ووصل: " + str(steps))


def index_of(factor) -> int:
    """يعيد فهرس الدرجة المطابقة تامًا في الجدول.

    العقد: القيمة غير الموجودة في ZOOM_LEVELS حرفيًا مرفوضة.
    """
    _require_factor(factor)
    for index, level in enumerate(ZOOM_LEVELS):
        if float(factor) == level:
            return index
    raise ZoomError("القيمة ليست من الدرجات المسموحة: " + str(factor))


def step_in(factor, steps: int = 1) -> float:
    """يتقدم خطوات نحو الدرجة الأكبر ويحصر عند آخر درجة.

    العقد: الناتج دائمًا عنصر من ZOOM_LEVELS.
    """
    _require_factor(factor)
    _require_steps(steps)
    index = index_of(factor)
    index = min(index + steps, len(ZOOM_LEVELS) - 1)
    return ZOOM_LEVELS[index]


def step_out(factor, steps: int = 1) -> float:
    """يتراجع خطوات نحو الدرجة الأصغر ويحصر عند أول درجة.

    العقد: الناتج دائمًا عنصر من ZOOM_LEVELS.
    """
    _require_factor(factor)
    _require_steps(steps)
    index = index_of(factor)
    index = max(index - steps, 0)
    return ZOOM_LEVELS[index]


def clamp_zoom(factor) -> float:
    """يحصر المعامل داخل نطاق الدرجات دون تقريبه لدرجة.

    العقد: أقل من 0.25 يعطي 0.25 وأكبر من 4.0 يعطي 4.0؛ وما بينهما
    يعود كما هو.
    """
    _require_factor(factor)
    value = float(factor)
    if value < ZOOM_LEVELS[0]:
        return ZOOM_LEVELS[0]
    if value > ZOOM_LEVELS[-1]:
        return ZOOM_LEVELS[-1]
    return value
