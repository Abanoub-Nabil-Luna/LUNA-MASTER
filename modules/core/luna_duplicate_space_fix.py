# -*- coding: utf-8 -*-
"""وحدة LUNA — مصلح الفراغات المكررة (luna_duplicate_space_fix).

يطوي تكرارات المسافة الأفقية إلى مسافة واحدة في كل سطر، حتميًا.

العقد:
- تتابع مسافتين فأكثر يصير مسافة واحدة.
- أسطر جديدة وجدولة تبقى كما هي دون مساس.
- بداية السطر وسطره قد يبدآن بمسافة واحدة إن كانت أصلية.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["SpaceFixError", "collapse_spaces"]


class SpaceFixError(ValueError):
    """خطأ مصلح الفراغات — الرسائل عربية للمستخدم."""


def collapse_spaces(text):
    """يطوي تكرارات المسافة إلى واحدة في كل موضع.

    أمثلة:
    - "أ   ب" تعطي "أ ب"، و"أ\n  ب" تعطي "أ\n ب".

    العقد: أسطر جديدة وجدولة دون مساس؛ ولا مسافتان متجاورتان
    في الناتج.
    """
    if not isinstance(text, str):
        raise SpaceFixError("المدخل يجب أن يكون نصًا")
    out = []
    prev_space = False
    for ch in text:
        if ch == " ":
            if not prev_space:
                out.append(ch)
            prev_space = True
        else:
            out.append(ch)
            prev_space = False
    return "".join(out)
