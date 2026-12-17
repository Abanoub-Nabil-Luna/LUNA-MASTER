# -*- coding: utf-8 -*-
"""وحدة VEIO — عدّاد طول الإدخال (veio_input_length_counter).

يقيس طول النص بوحدات محددة ويعيد القرار: قبول، أو تجاوز بالحد
المسموح — دون شبكة ولا ساعة.

العقد:
- الوحدات المدعومة حرفيًا: "chars" (عدد المحارف) و"utf8" (عدد
  البايتات بترميز UTF-8).
- الحد الأقصى يجب أن يكون عددًا صحيحًا موجبًا.
- النتيجة قاموس حتمي بالمفاتيح: "length" و"limit" و"within" و"over".
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["InputLengthError", "UNITS", "measure_length", "length_verdict"]


class InputLengthError(ValueError):
    """خطأ عدّ طول الإدخال — الرسائل عربية للمستخدم."""


UNITS = ("chars", "utf8")


def _require_unit(unit) -> None:
    """يفرض وحدة مدعومة حرفيًا."""
    if not isinstance(unit, str) or unit not in UNITS:
        raise InputLengthError("الوحدة يجب أن تكون إحدى: chars أو utf8")


def measure_length(text: str, unit: str = "chars") -> int:
    """يقيس طول النص بالوحدة المطلوبة.

    أمثلة:
    - ("أب", "chars") تعطي 2 و("أب", "utf8") تعطي 4.

    العقد: النص غير النصي مرفوض؛ والوحدة الحرفية فقط.
    """
    if not isinstance(text, str):
        raise InputLengthError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)
    _require_unit(unit)
    if unit == "chars":
        return len(text)
    return len(text.encode("utf-8"))


def length_verdict(text: str, limit: int, unit: str = "chars") -> dict:
    """يصدر قرار طول النص مقابل حد.

    أمثلة:
    - ("abc", 3) تعطي within=True وover=0، و("abcd", 3) تعطي
      within=False وover=1.

    العقد: الحد عدد صحيح موجب؛ والقرار حتمي بالمفاتيح الأربعة.
    """
    length = measure_length(text, unit)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise InputLengthError("الحد يجب أن يكون عددًا صحيحًا موجبًا")
    return {
        "length": length,
        "limit": limit,
        "within": length <= limit,
        "over": max(0, length - limit),
    }
