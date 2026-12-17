# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم موضع الشبكة (veio_grid_position_label).

يكوّن وسم عربي لموضع خلية في شبكة بأبعاد صريحة — أرقام خالصة
بلا واجهات.

العقد:
- الوسم: "صف R، عمود C" بأرقام 1-مبني (الخلية الأولى صف 1 عمود 1).
- row ضمن 1..rows وcol ضمن 1..cols؛ وخارجها مرفوض برسالة تذكر
  الحد.
- الأبعاد عددان صحيحان موجبان؛ وغير ذلك مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["GridLabelError", "grid_position_label"]


class GridLabelError(ValueError):
    """خطأ وسم الشبكة — الرسائل عربية للمستخدم."""


def _require_positive_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا موجبًا."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise GridLabelError(name + " يجب أن يكون عددًا صحيحًا")
    if value <= 0:
        raise GridLabelError(name + " يجب أن يكون موجبًا")


def grid_position_label(row: int, col: int, rows: int, cols: int) -> str:
    """يعيد وسم موضع خلية في شبكة.

    أمثلة:
    - (1, 1, 3, 4) تعطي "صف 1، عمود 1"، و(2, 3, 3, 4) تعطي
      "صف 2، عمود 3".

    العقد: الترقيم يبدأ من 1؛ والحدود شاملة حتى الأبعاد.
    """
    _require_positive_int(rows, "عدد الصفوف")
    _require_positive_int(cols, "عدد الأعمدة")
    _require_positive_int(row, "الصف")
    _require_positive_int(col, "العمود")
    if row > rows:
        raise GridLabelError("الصف خارج عدد الصفوف: " + str(row) + " > " + str(rows))
    if col > cols:
        raise GridLabelError("العمود خارج عدد الأعمدة: " + str(col) + " > " + str(cols))
    return "صف " + str(row) + "، عمود " + str(col)
