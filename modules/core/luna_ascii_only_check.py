# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص نص لاتيني خالص (luna_ascii_only_check).

يتحقق أن النص كل حروفه لاتينية قابلة للطباعة، حتميًا.

العقد:
- المقبول المحارف من المسافة إلى التلدة حصرًا.
- أي محرف عربي أو تحكم أو جديد يرفع زائفة.
- النص الفارغ مقبول (زائفة منطقية حقيقية للفراغ).
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["AsciiCheckError", "is_ascii_only"]


class AsciiCheckError(ValueError):
    """خطأ فحص اللاتينية — الرسائل عربية للمستخدم."""


def is_ascii_only(text):
    """يعيد true إن كان النص كله لاتينيًا قابلًا للطباعة.

    أمثلة:
    - "hello world" تعطي true، و"مرحبا" تعطي false، و"line" مع
      سطر جديد تعطي false.

    العقد: النتيجة منطقية حصرًا؛ والفراغ مقبول.
    """
    if not isinstance(text, str):
        raise AsciiCheckError("المدخل يجب أن يكون نصًا")
    for ch in text:
        if ch < " " or ch > "~":
            return False
    return True
