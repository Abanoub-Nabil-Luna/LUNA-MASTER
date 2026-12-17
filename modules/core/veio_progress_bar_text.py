# -*- coding: utf-8 -*-
"""وحدة VEIO — نص شريط التقدم (veio_progress_bar_text).

يرسم شريط تقدم نصيًا بعرض ثابت: أقواس معبأة بمحرف امتلاء ومحرف فراغ،
مع ملصق نسبة مئوية — رسم خالص لنسبة ممررة بلا ساعة ولا واجهة.

العقد:
- النسبة عدد بين 0.0 و1.0 (وتقبل الأعداد الصحيحة 0 و1)؛ وما خارج
  النطاق أو غير المنطقي مرفوض.
- الامتلاء = تقريب (النسبة × العرض) إلى أقرب عدد صحيح.
- محرا الامتلاء والفراغ محرفان مفردان مختلفان؛ والعرض بين 4 و100.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ProgressBarError", "render_bar", "render_with_label"]


class ProgressBarError(ValueError):
    """خطأ شريط التقدم — الرسائل عربية للمستخدم."""


def _require_fraction(fraction) -> None:
    """يفرض نسبة رقمية بين 0 و1 دون منطقية."""
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)):
        raise ProgressBarError("النسبة يجب أن تكون عددًا، ووصل: " + type(fraction).__name__)
    if fraction < 0 or fraction > 1:
        raise ProgressBarError("النسبة يجب أن تكون بين 0.0 و1.0، ووصلت: " + str(fraction))


def _require_width(width) -> None:
    """يفرض عرضًا صحيحًا بين 4 و100."""
    if not isinstance(width, int) or isinstance(width, bool):
        raise ProgressBarError("العرض يجب أن يكون عددًا صحيحًا")
    if width < 4 or width > 100:
        raise ProgressBarError("العرض يجب أن يكون بين 4 و100، ووصل: " + str(width))


def _require_marks(fill: str, empty: str) -> None:
    """يفرض محرفين مفردين مختلفين."""
    for name, mark in (("الامتلاء", fill), ("الفراغ", empty)):
        if not isinstance(mark, str) or len(mark) != 1:
            raise ProgressBarError("محرف " + name + " يجب أن يكون محرفًا واحدًا")
    if fill == empty:
        raise ProgressBarError("محرفا الامتلاء والفراغ يجب أن يكونا مختلفين")


def render_bar(fraction, width: int = 20, fill: str = "#", empty: str = "-") -> str:
    """يرسم شريط التقدم بين قوسين مربعين.

    أمثلة:
    - نسبة 0.5 وعرض 10 تعطي "[#####-----]".
    - نسبة 0 تعطي شريطًا فارغًا كليًا.

    العقد: طول الناتج = العرض + 2 للقوسين؛ وعدد محارف الامتلاء =
    تقريب (النسبة × العرض).
    """
    _require_fraction(fraction)
    _require_width(width)
    _require_marks(fill, empty)
    filled = int(fraction * width + 0.5)
    if filled > width:
        filled = width
    return "[" + fill * filled + empty * (width - filled) + "]"


def render_with_label(fraction, width: int = 20, fill: str = "#", empty: str = "-") -> str:
    """يرسم الشريط مع ملصق نسبة مئوية صحيحة في النهاية.

    العقد: الملصق نسبة صحيحة 0..100 بتقريب النسبة × 100؛ والناتج
    "شريط مسافة نسبة%".
    """
    bar = render_bar(fraction, width, fill, empty)
    percent = int(fraction * 100 + 0.5)
    if percent > 100:
        percent = 100
    return bar + " " + str(percent) + "%"
