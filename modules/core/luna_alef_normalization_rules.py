# -*- coding: utf-8 -*-
"""وحدة LUNA — قواعد توحيد الألف (luna_alef_normalization_rules).

توحّد صور الألف المختلفة (أ إ آ ٱ) إلى ألف مجردة لأغراض البحث
والمطابقة، مع خيارين صريحين: توحيد الألف المقصورة ى بياء، وتوحيد
التاء المربوطة ة بهاء.

العقد:
- توحيد الألف دائم؛ وخيارا الياء والتاء معطّلان افتراضيًا ولا
  يعملان إلا بمُمرَر صريح.
- لا يُمس أي محرف آخر (حروف، أرقام، لاتيني، تشكيل).
- الناتج حتمي واطمئناني: تطبيقه مرتين يعطي النتيجة نفسها.
- نوع غير نصي يرفع AlefNormalizeError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["AlefNormalizeError", "ALEF_FORMS", "normalize_alef", "normalize_for_search", "normalization_stats"]


class AlefNormalizeError(ValueError):
    """خطأ توحيد الألف — الرسائل عربية للمستخدم."""


ALEF_FORMS = "أإآٱ"


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise AlefNormalizeError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _normalize(text: str, unify_ya: bool, unify_taa: bool):
    """يطبق القواعد ويعيد (الناتج، إحصاء الاستبدالات)."""
    counts = {"alef": 0, "ya": 0, "taa": 0}
    out = []
    for ch in text:
        if ch in ALEF_FORMS:
            out.append("ا")
            counts["alef"] += 1
        elif ch == "ى" and unify_ya:
            out.append("ي")
            counts["ya"] += 1
        elif ch == "ة" and unify_taa:
            out.append("ه")
            counts["taa"] += 1
        else:
            out.append(ch)
    return "".join(out), counts


def normalize_alef(text: str, unify_ya: bool = False, unify_taa: bool = False) -> str:
    """يوحّد صور الألف مع خياري الياء والتاء الصريحين.

    أمثلة:
    - "أحمد آدم" تصير "احمد ادم".
    - "على" تبقى كما هي إلا إذا مُرّر unify_ya.

    العقد: الخيارات المنطقية فقط تُقبل؛ والنص بلا ألف يعود كما هو.
    """
    _require_text(text)
    if not isinstance(unify_ya, bool) or not isinstance(unify_taa, bool):
        raise AlefNormalizeError("الخيارات يجب أن تكون قيمًا منطقية")
    normalized, _counts = _normalize(text, unify_ya, unify_taa)
    return normalized


def normalize_for_search(text: str) -> str:
    """يوحّد الألف والياء المقصورة والتاء المربوطة معًا للمطابقة الواسعة.

    العقد: النتيجة تساوي normalize_alef(text, True, True) بالضبط.
    """
    _require_text(text)
    return normalize_alef(text, True, True)


def normalization_stats(text: str, unify_ya: bool = False, unify_taa: bool = False) -> Dict[str, int]:
    """يعرض عدد الاستبدالات لكل قاعدة.

    العقد: مجموع العدّات يساوي فرق طولي صفر (الاستبدال محرفًا بمحرف)؛
    والعدّات صفر للنص الخالي من محارف الاستبدال.
    """
    _require_text(text)
    if not isinstance(unify_ya, bool) or not isinstance(unify_taa, bool):
        raise AlefNormalizeError("الخيارات يجب أن تكون قيمًا منطقية")
    _normalized, counts = _normalize(text, unify_ya, unify_taa)
    return counts
