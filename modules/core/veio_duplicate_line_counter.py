# -*- coding: utf-8 -*-
"""وحدة VEIO — عدّاد الأسطر المكررة (veio_duplicate_line_counter).

يحصي تكرار كل سطر في قائمة ويعيد الأسطر المكررة وعددها — قوائم
خالصة بترتيب أول ظهور.

العقد:
- التقرير: قاموس من السطر المكرر (حرفيًا بعد الاقتطاع) إلى عدد
  وروده؛ والأسطر غير المكررة لا تظهر فيه.
- ترتيب التقرير بترتيب أول تكرار؛ والاقتطاع قبل العد.
- الإدخال قائمة نصوص؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["DuplicateLinesError", "count_duplicates"]


class DuplicateLinesError(ValueError):
    """خطأ عدّ المكرر — الرسائل عربية للمستخدم."""


def _require_lines(lines) -> None:
    """يفرض قائمة نصوص."""
    if not isinstance(lines, (list, tuple)):
        raise DuplicateLinesError("الأسطر يجب أن تكون قائمة")
    for line in lines:
        if not isinstance(line, str):
            raise DuplicateLinesError("كل سطر يجب أن يكون نصًا، ووصل: " + type(line).__name__)


def count_duplicates(lines: List[str]) -> Dict[str, int]:
    """يعيد الأسطر المكررة وأعدادها بترتيب أول تكرار.

    أمثلة:
    - ["أ", "ب", "أ"] تعطي {"أ": 2}، و["أ", "ب"] تعطي {}.

    العقد: الاقتطاع قبل العد؛ والتقرير للمكرر حصرًا؛ وحتمية
    كاملة.
    """
    _require_lines(lines)
    counts: Dict[str, int] = {}
    for line in lines:
        key = line.strip()
        counts[key] = counts.get(key, 0) + 1
    duplicates: Dict[str, int] = {}
    for key, value in counts.items():
        if value > 1:
            duplicates[key] = value
    return duplicates
