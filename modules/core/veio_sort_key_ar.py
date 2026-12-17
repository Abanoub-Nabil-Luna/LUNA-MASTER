# -*- coding: utf-8 -*-
"""وحدة VEIO — مفتاح ترتيب عربي (veio_sort_key_ar).

يبني مفتاح ترتيب حتميًا للنصوص العربية: إزالة التطويل وال حركات
الشائعة وطي الفراغات، ثم الترتيب الثابت على المفتاح — بلا شبكة.

العقد:
- المفتاح = النص بعد: اقتطاع الأطراف، طي الفراغات الداخلية، حذف
  التطويل "ـ" وحذف الحركات الثماني المكتوبة حرفيًا.
- الترتيب مستقر: المفاتيح المتساوية تحفظ ترتيبها الأصلي.
- العناصر غير النصية مرفوضة برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["SortKeyError", "DIACRITICS", "sort_key_ar", "sort_strings_ar"]


class SortKeyError(ValueError):
    """خطأ مفتاح الترتيب — الرسائل عربية للمستخدم."""


DIACRITICS = ("َ", "ً", "ُ", "ٌ", "ِ", "ٍ", "ّ", "ْ")


def sort_key_ar(text: str) -> Tuple[str]:
    """يبني مفتاح ترتيب من نص عربي.

    أمثلة:
    - "عـربي" تعطي مفتاحًا يساوي مفتاح "عربي".

    العقد: النص غير النصي مرفوض؛ والمفتاح حتمي في كل استدعاء.
    """
    if not isinstance(text, str):
        raise SortKeyError("العنصر يجب أن يكون نصًا، ووصل: " + type(text).__name__)
    stripped = text.strip()
    without_tatweel = stripped.replace("ـ", "")
    cleaned_chars: List[str] = []
    for char in without_tatweel:
        if char in DIACRITICS:
            continue
        cleaned_chars.append(char)
    joined = "".join(cleaned_chars)
    parts = [part for part in joined.split(" ") if part != ""]
    return (" ".join(parts),)


def sort_strings_ar(items: List[str]) -> List[str]:
    """يرتب قائمة نصوص عربية بمفتاح حتمي وترتيب مستقر.

    أمثلة:
    - ["ب", "أ"] تعطي ["أ", "ب"].

    العقد: الإدخال قائمة نصوص؛ والقائمة الأصلية لا تُعدل.
    """
    if not isinstance(items, (list, tuple)):
        raise SortKeyError("الإدخال يجب أن يكون قائمة")
    for item in items:
        if not isinstance(item, str):
            raise SortKeyError("كل عنصر يجب أن يكون نصًا")
    return sorted(items, key=sort_key_ar)
