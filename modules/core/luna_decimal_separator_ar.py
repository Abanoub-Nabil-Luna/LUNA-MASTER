# -*- coding: utf-8 -*-
"""وحدة LUNA — فاصل العشري العربي (luna_decimal_separator_ar).

يوحّد الفاصلة العشرية في النصوص الرقمية إلى "٫" العربية، ويكشف
الفواصل المتعددة — نصوص خالصة.

العقد:
- الفاصلة المقبولة للتحويل: "." و"٫"؛ وكلتاهما توحَّد إلى "٫".
- فاصلان فأكثر في النص خطأ مرفوض برسالة عربية (رقم بعشريتين
  بلا معنى).
- نص بلا فواصل يعود كما هو؛ وغير الأرقام لا يُمس.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DecimalSeparatorError", "ARABIC_DECIMAL", "unify_decimal_separator", "count_separators"]


class DecimalSeparatorError(ValueError):
    """خطأ فاصل العشري — الرسائل عربية للمستخدم."""


ARABIC_DECIMAL = "٫"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise DecimalSeparatorError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def count_separators(text: str) -> int:
    """يعدّ الفواصل العشرية المقبولة في النص.

    أمثلة:
    - "1.5" تعطي 1، و"1.5.2" تعطي 2، و"١٢٣" تعطي 0.

    العقد: العد للفاصلين المقبولين حصرًا؛ وحتمية كاملة.
    """
    _require_text(text)
    return text.count(".") + text.count(ARABIC_DECIMAL)


def unify_decimal_separator(text: str) -> str:
    """يوحّد الفاصلة العشرية إلى العربية "٫".

    أمثلة:
    - "1.5" تعطي "1٫5"، و"1٫5" تعطي "1٫5"، و"12" تعطي "12".

    العقد: أكثر من فاصل واحد رفض صريح؛ وغير الأرقام لا يُمس.
    """
    _require_text(text)
    total = count_separators(text)
    if total > 1:
        raise DecimalSeparatorError(
            "النص يحتوي أكثر من فاصلة عشرية واحدة، ووصل: " + str(total)
        )
    return text.replace(".", ARABIC_DECIMAL)
