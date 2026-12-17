# -*- coding: utf-8 -*-
"""وحدة LUNA — الأعداد المفردة بالكلمات (luna_number_in_words_ones).

جدول حرفي من 0..9 إلى كلماتها العربية: صفر، واحد، اثنان... —
نصوص خالصة.

العقد:
- المدعوم 0..9 من الجدول حصرًا؛ وخارجه مرفوض برسالة تذكر النطاق.
- الكلمات بصيغة الحال: "صفر، واحد، اثنان، ثلاثة، أربعة، خمسة،
  ستة، سبعة، ثمانية، تسعة".
- is_supported يفحص دون رفع خطأ.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["OnesWordsError", "ONES_WORDS", "number_word", "is_supported"]


class OnesWordsError(ValueError):
    """خطأ كلمات الأعداد — الرسائل عربية للمستخدم."""


ONES_WORDS = ("صفر", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة")


def _require_number(number) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(number, bool) or not isinstance(number, int):
        raise OnesWordsError("العدد يجب أن يكون عددًا صحيحًا")


def is_supported(number: int) -> bool:
    """يفحص أن العدد ضمن 0..9.

    أمثلة:
    - 5 مدعوم، و10 غير مدعوم.

    العقد: النتيجة True تعني نجاح number_word لنفسه العدد.
    """
    _require_number(number)
    return 0 <= number <= 9


def number_word(number: int) -> str:
    """يعيد كلمة العدد من الجدول.

    أمثلة:
    - 0 تعطي "صفر"، و2 تعطي "اثنان"، و9 تعطي "تسعة".

    العقد: خارج 0..9 رفض صريح برسالة واضحة.
    """
    _require_number(number)
    if not is_supported(number):
        raise OnesWordsError("العدد خارج النطاق المدعوم 0..9، ووصل: " + str(number))
    return ONES_WORDS[number]
