# -*- coding: utf-8 -*-
"""وحدة LUNA — ضامّ الشرطات (luna_hyphen_joiner).

يوحد الشرطات الفاصلة: تتابع الشرطات يصير واحدة وتُحذف الفراغات
حولها، حتميًا.

العقد:
- تتابع شرطتين فأكثر يصير شرطة واحدة.
- الفراغات المباشرة قبل الشرطة وبعدها تُحذف فيلتحق الطرفان.
- الشرطة الوحيدة بين كلمتين بلا فراغ تبقى كما هي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["HyphenJoinError", "join_hyphens"]


class HyphenJoinError(ValueError):
    """خطأ ضامّ الشرطات — الرسائل عربية للمستخدم."""


def join_hyphens(text):
    """يوحد الشرطات ويلتحم طرفها.

    أمثلة:
    - "كلمة - كلمة" تعطي "كلمة-كلمة"، و"أ--ب" تعطي "أ-ب".

    العقد: لا فراغ ملاصقًا لشرطة في الناتج؛ ولا شرطتان
    متجاورتان.
    """
    if not isinstance(text, str):
        raise HyphenJoinError("المدخل يجب أن يكون نصًا")
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "-":
            j = i
            while j < n and text[j] == "-":
                j += 1
            while out and out[-1] == " ":
                out.pop()
            out.append("-")
            while j < n and text[j] == " ":
                j += 1
            i = j
        else:
            out.append(ch)
            i += 1
    return "".join(out)
