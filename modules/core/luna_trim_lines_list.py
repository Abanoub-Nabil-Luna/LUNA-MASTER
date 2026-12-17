# -*- coding: utf-8 -*-
"""وحدة LUNA — اقتطاع أسطر القائمة (luna_trim_lines_list).

يقتطع فراغات طرف كل سطر في قائمة، مع خيار إسقاط الأسطر الفارغة
بعد الاقتطاع — قوائم خالصة.

العقد:
- trim_lines: يقتطع كل سطر ويحفظ عدد الأسطر والترتيب؛ والسطر
  الفارغ يبقى نصًا فارغًا.
- drop_blank_lines: يُسقط الأسطر التي تصبح فارغة بعد الاقتطاع.
- الإدخال قائمة نصوص؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["TrimLinesError", "trim_lines", "drop_blank_lines"]


class TrimLinesError(ValueError):
    """خطأ اقتطاع الأسطر — الرسائل عربية للمستخدم."""


def _require_lines(lines) -> None:
    """يفرض قائمة نصوص."""
    if not isinstance(lines, (list, tuple)):
        raise TrimLinesError("الأسطر يجب أن تكون قائمة")
    for line in lines:
        if not isinstance(line, str):
            raise TrimLinesError("كل سطر يجب أن يكون نصًا، ووصل: " + type(line).__name__)


def trim_lines(lines: List[str]) -> List[str]:
    """يقتطع فراغات طرف كل سطر محفظًا العدد والترتيب.

    أمثلة:
    - ["  أ  ", ""] تعطي ["أ", ""].

    العقد: عدد الأسطر ثابت؛ والترتيب محفوظ؛ وحتمية كاملة.
    """
    _require_lines(lines)
    return [line.strip() for line in lines]


def drop_blank_lines(lines: List[str]) -> List[str]:
    """يُسقط الأسطر الفارغة بعد الاقتطاع محفظًا ترتيب الباقي.

    أمثلة:
    - ["  أ  ", "   ", "ب"] تعطي ["أ", "ب"].

    العقد: الإسقاط بعد الاقتطاع حصرًا؛ ولا إعادة ترتيب.
    """
    _require_lines(lines)
    kept: List[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped == "":
            continue
        kept.append(stripped)
    return kept
