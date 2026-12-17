# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص مدى العدد (luna_number_range_check).

يتحقق أن عددًا يقع داخل مدى شامل الحدين، حتميًا.

العقد:
- المدى شامل الحدين: lo تساوي value تكفي للقبول.
- شرط البناء: الحد السفلي لا يتجاوز العلوي وإلا رفض.
- النتيجة منطقية حقيقية أو زائفة لا شيء ثالث.
- المدخلات أعداد صحيحة حصرًا؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["RangeCheckError", "in_range"]


class RangeCheckError(ValueError):
    """خطأ فحص المدى — الرسائل عربية للمستخدم."""


def in_range(value, lo, hi):
    """يعيد true إن كان العدد داخل المدى شاملًا الحدين.

    أمثلة:
    - (5, 1, 10) تعطي true، و(0, 1, 10) تعطي false، و
      (1, 1, 10) تعطي true.

    العقد: النتيجة منطقية حصرًا؛ والمدى المقلوب مرفوض.
    """
    for name, num in (("القيمة", value), ("الحد السفلي", lo), ("الحد العلوي", hi)):
        if isinstance(num, bool) or not isinstance(num, int):
            raise RangeCheckError(name + " يجب أن يكون عددًا صحيحًا")
    if lo > hi:
        raise RangeCheckError("الحد السفلي يجب أن يكون لا يتجاوز العلوي")
    return lo <= value <= hi
