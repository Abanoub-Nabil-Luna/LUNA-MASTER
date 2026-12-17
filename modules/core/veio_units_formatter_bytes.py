# -*- coding: utf-8 -*-
"""وحدة VEIO — منسّق أحجام الملفات (veio_units_formatter_bytes).

يحوّل عدد بايتات إلى نص مقروء بوحدات متدرجة (بايت، ك.ب، م.ب، ج.ب،
ت.ب) بقاعدة 1024 أو 1000 حسب الخيار، مع تقريب نصفي لأعلى على عُشر
الوحدة — تنسيق خالص لعدد ممرر بلا نظام ملفات.

العقد:
- الحجم عدد صحيح ≥ 0؛ والقيم المنطقية وغير الصحيحة مرفوضة.
- القاعدة الثنائية 1024 افتراضيًا، والقاعدة العشرية 1000 بخيار صريح.
- القيمة تحت الوحدة الأولى تبقى عددًا صحيحًا بلا كسور؛ وفوقها عُشر
  واحد بتقريب نصفي لأعلى، ويُحذف الكسر الصفري.
- تجاوز أكبر وحدة (ت.ب) مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["UnitsError", "UNITS", "format_bytes"]


class UnitsError(ValueError):
    """خطأ تنسيق الأحجام — الرسائل عربية للمستخدم."""


UNITS = ("بايت", "ك.ب", "م.ب", "ج.ب", "ت.ب")


def _require_size(size_bytes) -> None:
    """يفرض حجمًا صحيحًا غير سالب دون منطقية."""
    if not isinstance(size_bytes, int) or isinstance(size_bytes, bool):
        raise UnitsError("الحجم يجب أن يكون عددًا صحيحًا، ووصل: " + type(size_bytes).__name__)
    if size_bytes < 0:
        raise UnitsError("الحجم لا يمكن أن يكون سالبًا، ووصل: " + str(size_bytes))


def _round_tenth(value: float) -> str:
    """يقرب لأقرب عُشر بنصف لأعلى ويحذف الكسر الصفري."""
    tenth = int(value * 10 + 0.5)
    if tenth % 10 == 0:
        return str(tenth // 10)
    whole, frac = divmod(tenth, 10)
    return str(whole) + "." + str(frac)


def format_bytes(size_bytes: int, decimal: bool = False) -> str:
    """يعرض الحجم بأكبر وحدة تناسبه بعُشر واحد كحد أقصى.

    أمثلة:
    - 512 تعطي "512 بايت"، و1536 تعطي "1.5 ك.ب".
    - 1000 بالقاعدة العشرية تعطي "1 ك.ب".

    العقد: نفس المدخل والخيار يعطيان نفس النص دائمًا؛ والوحدة من جدول
    UNITS الثابت؛ و0 يعطي "0 بايت" في القاعدتين.
    """
    _require_size(size_bytes)
    if decimal is True:
        base = 1000
    elif decimal is False:
        base = 1024
    else:
        raise UnitsError("خيار القاعدة يجب أن يكون منطقيًا")
    if size_bytes < base:
        return str(size_bytes) + " " + UNITS[0]
    value = float(size_bytes)
    unit_index = 0
    while value >= base:
        value = value / base
        unit_index += 1
        if unit_index >= len(UNITS):
            raise UnitsError("الحجم يتجاوز نطاق الوحدات المدعومة (ت.ب)")
    return _round_tenth(value) + " " + UNITS[unit_index]
