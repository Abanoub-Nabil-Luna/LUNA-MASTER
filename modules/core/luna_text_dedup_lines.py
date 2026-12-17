# -*- coding: utf-8 -*-
"""وحدة LUNA — مزيل تكرار الأسطر (luna_text_dedup_lines).

يحذف تكرار الأسطر غير الفارغة مع إبقاء أول ظهور وترتيبه، حتميًا.

العقد:
- التكرار تطابق نصي تام للسطر بعد إزالة الفراغ الطرفي.
- الأسطر الفارغة تُحفظ كلها فهي بنية لا محتوى.
- الترتيب ترتيب أول ظهور حصرًا.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["DedupLinesError", "dedup_lines"]


class DedupLinesError(ValueError):
    """خطأ مزيل التكرار — الرسائل عربية للمستخدم."""


def dedup_lines(text):
    """يعيد الأسطر بعد حذف تكرار غير الفارغ منها.

    أمثلة:
    - "أ\nب\nأ" تعطي "أ\nب"، و"أ\n\nأ" تعطي "أ\n\n" مع بقاء
      السطر الفارغ.

    العقد: عدد الأسطر لا يزيد؛ وترتيب أول ظهور محفوظ.
    """
    if not isinstance(text, str):
        raise DedupLinesError("المدخل يجب أن يكون نصًا")
    lines = text.split("\n")
    seen = set()
    out = []
    for line in lines:
        if line.strip() == "":
            out.append(line)
            continue
        key = line.strip()
        if key in seen:
            continue
        seen.add(key)
        out.append(line)
    return "\n".join(out)
