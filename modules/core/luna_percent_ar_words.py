# -*- coding: utf-8 -*-
"""وحدة LUNA — عبارات النسب بالعربية (luna_percent_ar_words).

يكوّن عبارة نسبة رقمية موحدة، ويترجم النسب الشائعة إلى كلماتها
من جدول حرفي — نصوص خالصة.

العقد:
- العبارة: العدد الصحيح + " بالمئة"، للنطاق 0..100 حصرًا.
- الكلمات الحرفية: 25 "الربع"، 50 "النصف"، 75 "ثلاثة أرباع"،
  100 "كامل"؛ وغير المذكور يعطي None دون رفع خطأ.
- خارج 0..100 أو غير الصحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, Optional

__all__ = ["PercentWordsError", "PERCENT_WORDS", "percent_phrase", "percent_word"]


class PercentWordsError(ValueError):
    """خطأ عبارات النسب — الرسائل عربية للمستخدم."""


PERCENT_WORDS: Dict[int, str] = {
    25: "الربع",
    50: "النصف",
    75: "ثلاثة أرباع",
    100: "كامل",
}


def _require_percent(percent) -> None:
    """يفرض نسبة صحيحة ضمن 0..100."""
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise PercentWordsError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise PercentWordsError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))


def percent_phrase(percent: int) -> str:
    """يكوّن عبارة نسبة موحدة.

    أمثلة:
    - 50 تعطي "50 بالمئة" و0 تعطي "0 بالمئة".

    العقد: الصيغة ثابتة: العدد ثم " بالمئة".
    """
    _require_percent(percent)
    return str(percent) + " بالمئة"


def percent_word(percent: int) -> Optional[str]:
    """يعيد كلمة النسبة الشائعة أو None لغير المذكور.

    أمثلة:
    - 50 تعطي "النصف"، و30 تعطي None.

    العقد: الجدول حرفي فقط؛ وغير المذكور ليس خطأ.
    """
    _require_percent(percent)
    return PERCENT_WORDS.get(percent)
