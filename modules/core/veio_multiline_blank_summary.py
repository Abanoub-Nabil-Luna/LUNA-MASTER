# -*- coding: utf-8 -*-
"""وحدة VEIO — ملخص الأسطر الفارغة (veio_multiline_blank_summary).

يلخص قائمة أسطر: الإجمالي والفارغ وغير الفارغ، وموضع أول سطر
غير فارغ — قوائم خالصة.

العقد:
- الفارغ: السطر الذي يصير فارغًا بعد اقتطاع الفراغات.
- الملخص بالمفاتيح: total وblank وnonblank، ومجموعها الأخيران
  يساوي الأول.
- أول غير فارغ: فهرسه من صفر، و-1 إن لم يوجد؛ والاقتطاع قبل
  الفحص.
- الإدخال قائمة نصوص؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["BlankSummaryError", "blank_summary", "first_nonblank_index"]


class BlankSummaryError(ValueError):
    """خطأ ملخص الأسطر — الرسائل عربية للمستخدم."""


def _require_lines(lines) -> None:
    """يفرض قائمة نصوص."""
    if not isinstance(lines, (list, tuple)):
        raise BlankSummaryError("الأسطر يجب أن تكون قائمة")
    for line in lines:
        if not isinstance(line, str):
            raise BlankSummaryError("كل سطر يجب أن يكون نصًا، ووصل: " + type(line).__name__)


def blank_summary(lines: List[str]) -> Dict[str, int]:
    """يلخص عدد الأسطر الكلي والفارغ وغير الفارغ.

    أمثلة:
    - ["أ", "", "  ", "ب"] تعطي {"total": 4, "blank": 2, "nonblank": 2}.

    العقد: blank + nonblank = total دائمًا؛ والقائمة الفارغة
    أصفار كاملة.
    """
    _require_lines(lines)
    total = len(lines)
    blank = 0
    for line in lines:
        if line.strip() == "":
            blank += 1
    return {"total": total, "blank": blank, "nonblank": total - blank}


def first_nonblank_index(lines: List[str]) -> int:
    """يعيد فهرس أول سطر غير فارغ أو -1.

    أمثلة:
    - ["", "  ", "أ"] تعطي 2، و["", "  "] تعطي -1.

    العقد: الفهرس من صفر؛ والاقتطاع قبل الفحص؛ و-1 للادنى لا
    خطأ.
    """
    _require_lines(lines)
    for index, line in enumerate(lines):
        if line.strip() != "":
            return index
    return -1
