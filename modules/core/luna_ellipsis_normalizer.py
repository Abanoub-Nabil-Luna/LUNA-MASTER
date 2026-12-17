# -*- coding: utf-8 -*-
"""وحدة LUNA — موحّد علامة الحذف (luna_ellipsis_normalizer).

يستبدل كل تتابع من ثلاث نقاط فأكثر بعلامة حذف واحدة، حتميًا.

العقد:
- ثلاث نقاط لاتينية متتالية فأكثر تصير محرف حذف واحد.
- نقطة أو نقطتان تبقيان كما هما دون مساس.
- علامة الحذف الجاهزة تبقى كما هي ولا تُضاعف.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["EllipsisError", "normalize_ellipsis"]


class EllipsisError(ValueError):
    """خطأ موحّد الحذف — الرسائل عربية للمستخدم."""


def normalize_ellipsis(text):
    """يستبدل تتابعات النقاط الطويلة بمحرف حذف واحد.

    أمثلة:
    - "انتظر..." تعطي "انتظر\u2026"، و"نقطة. نقطتان.." تبقى
      كما هما.

    العقد: لا يبقى في الناتج تتابع من ثلاث نقاط فأكثر.
    """
    if not isinstance(text, str):
        raise EllipsisError("المدخل يجب أن يكون نصًا")
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == ".":
            j = i
            while j < n and text[j] == ".":
                j += 1
            run = j - i
            if run >= 3:
                out.append("\u2026")
            else:
                out.append("." * run)
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)
