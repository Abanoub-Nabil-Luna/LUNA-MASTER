# -*- coding: utf-8 -*-
"""وحدة LUNA — أسماء الفصول المرقمة (luna_chapter_number_words).

يكوّن عنوان فصل عربي: "الفصل" + الاسم الترتيبي من جدول 1..12 —
نصوص خالصة.

العقد:
- المدعوم 1..12 من جدول الترتيبيات المعروف؛ وخارجه مرفوض برسالة
  تذكر النطاق.
- الصيغة الثابتة: "الفصل " + الترتيبي (مثل "الفصل الثالث").
- chapter_index(title) يعيد الرقم من العنوان الصحيح الصيغة أو
  None لغيرها.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ChapterWordsError", "CHAPTER_ORDINALS", "chapter_title", "chapter_index"]


class ChapterWordsError(ValueError):
    """خطأ أسماء الفصول — الرسائل عربية للمستخدم."""


CHAPTER_ORDINALS = {
    1: "الأول",
    2: "الثاني",
    3: "الثالث",
    4: "الرابع",
    5: "الخامس",
    6: "السادس",
    7: "السابع",
    8: "الثامن",
    9: "التاسع",
    10: "العاشر",
    11: "الحادي عشر",
    12: "الثاني عشر",
}


def _require_number(number) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(number, bool) or not isinstance(number, int):
        raise ChapterWordsError("رقم الفصل يجب أن يكون عددًا صحيحًا")


def chapter_title(number: int) -> str:
    """يعيد عنوان الفصل بالترتيبي.

    أمثلة:
    - 3 تعطي "الفصل الثالث"، و12 تعطي "الفصل الثاني عشر".

    العقد: النطاق 1..12 حصرًا؛ والصيغة "الفصل " + الاسم.
    """
    _require_number(number)
    if number not in CHAPTER_ORDINALS:
        raise ChapterWordsError("رقم الفصل خارج النطاق المدعوم 1..12، ووصل: " + str(number))
    return "الفصل " + CHAPTER_ORDINALS[number]


def chapter_index(title: str):
    """يعيد رقم الفصل من عنوان صحيح الصيغة أو None.

    أمثلة:
    - "الفصل الثالث" تعطي 3، و"المقدمة" تعطي None.

    العقد: المطابقة الصيغة الثابتة حصرًا؛ وغير المطابق ليس خطأ.
    """
    if not isinstance(title, str):
        raise ChapterWordsError("العنوان يجب أن يكون نصًا، ووصل: " + type(title).__name__)
    target = title.strip()
    if not target.startswith("الفصل "):
        return None
    ordinal = target[len("الفصل "):]
    for number, name in CHAPTER_ORDINALS.items():
        if name == ordinal:
            return number
    return None
