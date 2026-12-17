# -*- coding: utf-8 -*-
"""وحدة LUNA — ضاغط الفواصل المنقوطة (luna_semicolon_squasher).

يوحد تكرارات الفاصلة المنقوطة العربية واللاتينية إلى واحدة
عربية، حتميًا.

العقد:
- أي تتابع من فاصلة منقوطة عربية أو لاتينية يصير واحدة عربية.
- الفراغات المباشرة قبلها تُحذف وما بعدها يبقى كما هو.
- سائر النص دون تغيير؛ والنص الفارغ يعود فارغًا.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["SemicolonSquashError", "squash_semicolons"]

_SEMIS = ";\u061b"


class SemicolonSquashError(ValueError):
    """خطأ ضاغط الفواصل — الرسائل عربية للمستخدم."""


def squash_semicolons(text):
    """يوحد تكرارات الفاصلة المنقوطة إلى واحدة عربية.

    أمثلة:
    - "أ ؛ ب" تعطي "أ؛ ب"، و"أ؛؛؛ب" تعطي "أ؛ب"، و"أ; ب"
      تعطي "أ؛ ب".

    العقد: لا تظهر فاصلة لاتينية في الناتج؛ ولا فراغ قبلها.
    """
    if not isinstance(text, str):
        raise SemicolonSquashError("المدخل يجب أن يكون نصًا")
    out = []
    in_run = False
    for ch in text:
        if ch in _SEMIS:
            if not in_run:
                while out and out[-1] == " ":
                    out.pop()
                out.append("\u061b")
                in_run = True
            continue
        out.append(ch)
        in_run = False
    return "".join(out)
