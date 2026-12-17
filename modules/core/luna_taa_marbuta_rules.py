# -*- coding: utf-8 -*-
"""وحدة LUNA — قواعد التاء المربوطة (luna_taa_marbuta_rules).

يكشف نهاية التاء المربوطة ويحوّلها إلى هاء في نطاق الكلمة —
نصوص خالصة بلا تحليل صرفي.

العقد:
- الكلمة المنتهية بـ "ة" تعيد نسخة منتهية بـ "ه"؛ وغير المنتهية
  بها تعود كما هي.
- الكلمة الفارغة تعود كما هي (لا رفض).
- الكشف: نهاية الكلمة "ة" يعني أنهيَة (feminine ending).
- غير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TaaMarbutaError", "TAA_MARBUTA", "HAA", "strip_taa_marbuta", "is_feminine_ending"]


class TaaMarbutaError(ValueError):
    """خطأ قواعد التاء المربوطة — الرسائل عربية للمستخدم."""


TAA_MARBUTA = "ة"
HAA = "ه"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise TaaMarbutaError("المدخل يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def strip_taa_marbuta(word: str) -> str:
    """يحوّل نهاية التاء المربوطة إلى هاء.

    أمثلة:
    - "مدرسة" تعطي "مدرسه"، و"كتاب" تعطي "كتاب".

    العقد: الاقتطاع من النهاية حصرًا؛ والكلمة الفارغة كما هي.
    """
    _require_text(word)
    if word.endswith(TAA_MARBUTA):
        return word[:-1] + HAA
    return word


def is_feminine_ending(word: str) -> bool:
    """يفحص انتهاء الكلمة بتاء مربوطة.

    أمثلة:
    - "شجرة" تعطي True و"كتاب" تعطي False.

    العقد: فحص حتمي نصي خالص.
    """
    _require_text(word)
    return word.endswith(TAA_MARBUTA)
