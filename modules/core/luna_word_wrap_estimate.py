# -*- coding: utf-8 -*-
"""وحدة LUNA — تقدير لف الأسطر (luna_word_wrap_estimate).

يقدّر عدد الأسطر الناتجة عن لف كلمات نص في عرض ثابت، حتميًا.

العقد:
- النص يُجزأ على الفراغات وتُحزم الكلمات جشعًا في أسطر.
- الكلمة الأطول من العرض تأخذ سطرًا وحدها دون كسرها.
- النص الفارغ أو الفراغات فقط يعطي صفر أسطر.
- العرض عدد صحيح موجب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قياس خطوط.
"""

__all__ = ["WrapEstimateError", "wrapped_line_count"]


class WrapEstimateError(ValueError):
    """خطأ تقدير اللف — الرسائل عربية للمستخدم."""


def wrapped_line_count(text, width):
    """يعيد العدد الأدنى المقدّر للأسطر بعد لف النص عند العرض.

    أمثلة:
    - ("أ ب ج", 3) تعطي 1، و("أ ب ج", 2) تعطي 2، وكلمة أطول
      من العرض تحتسب سطرًا وحدها.

    العقد: النتيجة عدد صحيح غير سالب؛ والنص الفارغ يعطي صفرًا.
    """
    if not isinstance(text, str):
        raise WrapEstimateError("النص يجب أن يكون نصًا")
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        raise WrapEstimateError("العرض يجب أن يكون عددًا صحيحًا موجبًا")
    words = text.split()
    if not words:
        return 0
    lines = 1
    current = 0
    for word in words:
        wlen = len(word)
        if wlen > width:
            if current > 0:
                lines += 1
                current = 0
            lines += 1
            continue
        if current == 0:
            current = wlen
        elif current + 1 + wlen <= width:
            current += 1 + wlen
        else:
            lines += 1
            current = wlen
    return lines
