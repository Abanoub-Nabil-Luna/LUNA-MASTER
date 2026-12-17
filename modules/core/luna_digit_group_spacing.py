# -*- coding: utf-8 -*-
"""وحدة LUNA — تباعد مجموعات الأرقام (luna_digit_group_spacing).

يقسّم سلسلة أرقام لاتينية مجموعات ثلاثية من اليمين بمسافات،
حتميًا.

العقد:
- المجموعة الثلاثية من اليمين؛ والبقية مجموعة أخيرة أصغر.
- الفاصل مسافة واحدة بلا فراغات زائدة.
- المدخل أرقام لاتينية حصرًا؛ وأي محرف آخر مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["DigitGroupError", "group_digits"]


class DigitGroupError(ValueError):
    """خطأ تباعد الأرقام — الرسائل عربية للمستخدم."""


def group_digits(digits):
    """يقسّم سلسلة الأرقام مجموعات ثلاثية من اليمين بمسافات.

    أمثلة:
    - "1234567" تعطي "1 234 567"، و"123" تعطي "123"، و
      "12" تعطي "12".

    العقد: الأرقام نفسها بترتيبها؛ وفواصل مسافات فقط.
    """
    if not isinstance(digits, str):
        raise DigitGroupError("المدخل يجب أن يكون نصًا")
    if digits == "":
        raise DigitGroupError("السلسلة يجب أن تكون غير فارغة")
    for ch in digits:
        if ch < "\u0030" or ch > "\u0039":
            raise DigitGroupError("السلسلة تقبل أرقامًا لاتينية حصرًا")
    parts = []
    i = len(digits)
    while i > 3:
        parts.append(digits[i - 3:i])
        i -= 3
    parts.append(digits[:i])
    return " ".join(reversed(parts))
