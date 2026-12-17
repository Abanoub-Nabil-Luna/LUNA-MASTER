# -*- coding: utf-8 -*-
"""وحدة VEIO — حروف أعمدة الجداول (veio_column_letter_label).

يحوّل فهرس عمود صفر-مبني إلى تسمية حرفية مثل جداول البيانات:
A..Z ثم AA.. — نصوص خالصة.

العقد:
- الفهرس 0 يعطي "A" و25 يعطي "Z" و26 يعطي "AA" و701 يعطي "ZZ".
- النطاق المدعوم 0..701 (حرفان كحد أقصى)؛ وخارجه مرفوض برسالة
  تذكر النطاق.
- الحروف لاتينية كبيرة حصرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ColumnLetterError", "MAX_COLUMN_INDEX", "column_letter"]


class ColumnLetterError(ValueError):
    """خطأ حروف الأعمدة — الرسائل عربية للمستخدم."""


MAX_COLUMN_INDEX = 701


def _require_index(index) -> None:
    """يفرض فهرسًا صحيحًا ضمن 0..701."""
    if isinstance(index, bool) or not isinstance(index, int):
        raise ColumnLetterError("فهرس العمود يجب أن يكون عددًا صحيحًا")
    if index < 0 or index > MAX_COLUMN_INDEX:
        raise ColumnLetterError("فهرس العمود خارج النطاق 0..701، ووصل: " + str(index))


def column_letter(index: int) -> str:
    """يعيد تسمية العمود الحرفية.

    أمثلة:
    - 0 تعطي "A"، و25 تعطي "Z"، و26 تعطي "AA"، و701 تعطي "ZZ".

    العقد: النظام الموضعي؛ وحتمي كامل.
    """
    _require_index(index)
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if index < 26:
        return letters[index]
    remainder = index % 26
    quotient = index // 26
    return letters[quotient - 1] + letters[remainder]
