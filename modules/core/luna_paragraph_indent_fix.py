# -*- coding: utf-8 -*-
"""وحدة LUNA — مصلح بادئة الفقرات (luna_paragraph_indent_fix).

يزيل الفراغات البادئة من كل سطر في نص متعدد الأسطر، حتميًا.

العقد:
- كل سطر يُقص بادئته من مسافات وجدولة حصرًا.
- الأسطر الفارغة تبقى فارغة دون مساس.
- نهايات الأسطر ونهاية النص تبقى كما هي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["IndentFixError", "strip_leading_indent"]


class IndentFixError(ValueError):
    """خطأ مصلح البادئة — الرسائل عربية للمستخدم."""


def strip_leading_indent(text):
    """يعيد النص بعد إزالة بادئة الفراغ من كل سطر.

    أمثلة:
    - "أ\n  ب\n\tج" تعطي "أ\nب\nج".

    العقد: عدد الأسطر ثابت؛ ولا سطر يبدأ بفراغ في الناتج.
    """
    if not isinstance(text, str):
        raise IndentFixError("المدخل يجب أن يكون نصًا")
    lines = text.split("\n")
    out = []
    for line in lines:
        stripped = line.lstrip(" \t")
        out.append(stripped)
    return "\n".join(out)
