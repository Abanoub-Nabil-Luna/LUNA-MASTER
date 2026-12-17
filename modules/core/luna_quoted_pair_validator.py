# -*- coding: utf-8 -*-
"""وحدة LUNA — متحقق أزواج علامات الاقتباس (luna_quoted_pair_validator).

يفحص توازن زوجي « و » في نص عربي حتميًا.

العقد:
- الفتح يزيد العمق والغلق ينقصه؛ والغلق قبل أي فتح خطأ محسوب.
- النهاية يجب أن تكون بعمق صفر وإلا فالنص فيه فتح غير مغلق.
- النتيجة قاموس ثابت المفاتيح: ok وopens وcloses وunbalanced.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قراءة شاشة.
"""

__all__ = ["QuotePairError", "quote_pair_report"]


class QuotePairError(ValueError):
    """خطأ متحقق الاقتباس — الرسائل عربية للمستخدم."""


def quote_pair_report(text):
    """يعيد تقرير توازن أزواج الاقتباس المفرغة في النص.

    أمثلة:
    - نص فيه فتح وغلق متوازن يعيد ok بقيمة true، وفتح بلا
      غلق يعيد ok بقيمة false وunbalanced بواحد.

    العقد: ok تساوي true فقط حين لا ينزل العمق تحت الصفر
    وينتهي النص بعمق صفر.
    """
    if not isinstance(text, str):
        raise QuotePairError("المدخل يجب أن يكون نصًا")
    opens = 0
    closes = 0
    depth = 0
    unbalanced = 0
    for ch in text:
        if ch == "\u00ab":
            opens += 1
            depth += 1
        elif ch == "\u00bb":
            closes += 1
            depth -= 1
            if depth < 0:
                unbalanced += 1
                depth = 0
    if depth != 0:
        unbalanced += depth
    return {
        "ok": depth == 0 and unbalanced == 0,
        "opens": opens,
        "closes": closes,
        "unbalanced": unbalanced,
    }
