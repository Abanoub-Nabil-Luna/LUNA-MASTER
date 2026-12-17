# -*- coding: utf-8 -*-
"""وحدة VEIO — أعمدة جدول متساوية (veio_table_column_widths).

يقسّم عرضًا كليًا على أعمدة متساوية مع توزيع الباقي على الأعمدة
الأولى، وحدًا أدنى لكل عمود — حساب صحيح خالص.

العقد:
- التوزيع: القاعدة = العرض الكلي ÷ عدد الأعمدة (مقام لأسفل)،
  والباقي وحدة لكل عمود من اليسار حتى ينفد.
- الحد الأدنى: لا يجوز أن يقل أي عمود عنه؛ ولو لم يتسع العرض
  الكلي للحد الأدنى في كل الأعمدة رُفض الطلب برسالة عربية.
- عدد الأعمدة موجب والعرض الكلي غير سالب؛ وغير ذلك مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["ColumnWidthsError", "column_widths", "sum_widths"]


class ColumnWidthsError(ValueError):
    """خطأ أعمدة الجدول — الرسائل عربية للمستخدم."""


def _require_int(value, name: str, minimum: int) -> None:
    """يفرض عددًا صحيحًا يساوي الحد أو يزيد."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ColumnWidthsError(name + " يجب أن يكون عددًا صحيحًا")
    if value < minimum:
        raise ColumnWidthsError(name + " يجب أن يكون " + str(minimum) + " على الأقل")


def column_widths(total_width: int, columns: int, min_width: int = 1) -> List[int]:
    """يقسّم العرض الكلي على الأعمدة بتساوٍ مع توزيع الباقي.

    أمثلة:
    - (100, 3) تعطي [34, 33, 33].

    العقد: مجموع النتيجة يساوي العرض الكلي دائمًا؛ وكل عمود يحقق
    الحد الأدنى؛ والباقي للأعمدة الأولى بالترتيب.
    """
    _require_int(total_width, "العرض الكلي", 0)
    _require_int(columns, "عدد الأعمدة", 1)
    _require_int(min_width, "الحد الأدنى", 1)
    if total_width < columns * min_width:
        raise ColumnWidthsError(
            "العرض الكلي لا يتسع للحد الأدنى في كل الأعمدة: "
            + str(total_width) + " < " + str(columns) + " × " + str(min_width)
        )
    base = total_width // columns
    remainder = total_width % columns
    widths: List[int] = []
    for index in range(columns):
        extra = 1 if index < remainder else 0
        widths.append(base + extra)
    return widths


def sum_widths(widths: List[int]) -> int:
    """يجمع قائمة أعمدة بعد التحقق أنها أعداد صحيحة موجبة.

    أمثلة:
    - [34, 33, 33] تعطي 100.

    العقد: القائمة غير فارغة وعناصرها أعداد صحيحة موجبة؛ وغير
    ذلك مرفوض.
    """
    if not isinstance(widths, (list, tuple)) or len(widths) == 0:
        raise ColumnWidthsError("قائمة الأعمدة يجب أن تكون غير فارغة")
    total = 0
    for width in widths:
        if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
            raise ColumnWidthsError("كل عمود يجب أن يكون عددًا صحيحًا موجبًا")
        total += width
    return total
