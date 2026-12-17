# -*- coding: utf-8 -*-
"""وحدة LUNA — المئات بالكلمات (luna_hundreds_words_ar).

جدول حرفي من 100..900 بخطوة مئة إلى كلماتها العربية — نصوص
خالصة.

العقد:
- المدعوم مضاعفات المئة من 100 إلى 900 من الجدول حصرًا؛ وخارجه
  مرفوض برسالة تذكر النطاق.
- الكلمات بصيغة "مئة، مئتان، ثلاثمئة، أربعمئة، خمسمئة، ستمئة،
  سبعمئة، ثمانمئة، تسعمئة".
- is_supported يفحص دون رفع خطأ.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["HundredsWordsError", "HUNDREDS_WORDS", "hundred_word", "is_supported_hundred"]


class HundredsWordsError(ValueError):
    """خطأ كلمات المئات — الرسائل عربية للمستخدم."""


HUNDREDS_WORDS = {
    100: "مئة",
    200: "مئتان",
    300: "ثلاثمئة",
    400: "أربعمئة",
    500: "خمسمئة",
    600: "ستمئة",
    700: "سبعمئة",
    800: "ثمانمئة",
    900: "تسعمئة",
}


def _require_number(number) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(number, bool) or not isinstance(number, int):
        raise HundredsWordsError("العدد يجب أن يكون عددًا صحيحًا")


def is_supported_hundred(number: int) -> bool:
    """يفحص أن العدد مضاعف مئة ضمن 100..900.

    أمثلة:
    - 300 مدعوم، و350 و1000 غير مدعومين.

    العقد: الفحص المطابق للجدول؛ وحتمي كامل.
    """
    _require_number(number)
    return number in HUNDREDS_WORDS


def hundred_word(number: int) -> str:
    """يعيد كلمة المئة من الجدول.

    أمثلة:
    - 100 تعطي "مئة"، و200 تعطي "مئتان"، و900 تعطي "تسعمئة".

    العقد: خارج مضاعفات المئة 100..900 رفض صريح.
    """
    _require_number(number)
    if not is_supported_hundred(number):
        raise HundredsWordsError("العدد ليس مضاعف مئة ضمن 100..900، ووصل: " + str(number))
    return HUNDREDS_WORDS[number]
