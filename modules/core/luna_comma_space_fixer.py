# -*- coding: utf-8 -*-
"""وحدة LUNA — مصلح فراغ الفاصلة العربية (luna_comma_space_fixer).

يوحد الفراغ حول الفاصلة العربية: بلا فراغ قبلها وواحد بعدها،
حتميًا.

العقد:
- الفاصلة العربية وحدها موضوع المعالجة؛ وسائر النص دون مساس.
- تُحذف الفراغات قبلها وتُضبط مسافة واحدة بعدها إن لم يكن
  آخر النص.
- تكرار الفاصلة يُطوى إلى واحدة.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["CommaFixError", "fix_comma_spaces"]


class CommaFixError(ValueError):
    """خطأ مصلح الفاصلة — الرسائل عربية للمستخدم."""


def fix_comma_spaces(text):
    """يوحد الفراغ حول كل فاصلة عربية في النص.

    أمثلة:
    - "أ ، ب" تعطي "أ، ب"، و"أ،ب" تعطي "أ، ب"، و"أ،،ب" تعطي
      "أ، ب".

    العقد: لا فراغ قبل الفاصلة؛ ومسافة واحدة بعدها إلا آخر النص.
    """
    if not isinstance(text, str):
        raise CommaFixError("المدخل يجب أن يكون نصًا")
    out = []
    in_run = False
    for ch in text:
        if ch == "\u060c":
            if not in_run:
                while out and out[-1] == " ":
                    out.pop()
                out.append("\u060c")
                in_run = True
            continue
        if in_run:
            if ch == " ":
                continue
            out.append(" ")
            out.append(ch)
            in_run = False
            continue
        out.append(ch)
    return "".join(out)
