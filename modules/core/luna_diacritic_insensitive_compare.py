# -*- coding: utf-8 -*-
"""وحدة LUNA — مقارنة غير حساسة للتشكيل (luna_diacritic_insensitive_compare).

توحّد نصين عربيين للمقارنة: إزالة التشكيل، وتوحيد صور الألف، وتوحيد
الألف المقصورة والتاء المربوطة — ثم مقارنة نصية تامة — تحضير خالص
للبحث والمطابقة.

العقد:
- التوحيد يشمل: حذف علامات التشكيل الاثنتي عشرة، وتوحيد أ إ آ ٱ إلى
  ا، وى إلى ي، وة إلى ه.
- لا يُمس أي محرف آخر (حروف وأرقام ولاتيني ومسافات).
- المقارنة تامة بعد التوحيد؛ والنصان الفارغان متطابقان.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DiCompareError", "TASHKEEL_MARKS", "strip_marks", "normalize_for_compare", "compare_loose"]


class DiCompareError(ValueError):
    """خطأ المقارنة المتساهلة — الرسائل عربية للمستخدم."""


TASHKEEL_MARKS = frozenset("ًٌٍَُِّْٰٕٓٔ")


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise DiCompareError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def strip_marks(text: str) -> str:
    """يزيل علامات التشكيل ويُبقي كل شيء آخر.

    العقد: الناتج لا يحوي أي محرف من TASHKEEL_MARKS.
    """
    _require_text(text)
    return "".join(ch for ch in text if ch not in TASHKEEL_MARKS)


def has_marks(text: str) -> bool:
    """يفحص وجود أي علامة تشكيل.

    العقد: النتيجة تساوي أن طول النص أكبر من طول نسخته المجردة.
    """
    _require_text(text)
    return any(ch in TASHKEEL_MARKS for ch in text)


def normalize_for_compare(text: str) -> str:
    """يوحّد النص كاملًا للمقارنة المتساهلة.

    أمثلة:
    - "مُحَمَّد" و"محمد" تُوحَّدان إلى النص نفسه.
    - "على" تصير "علي" و"مدرسة" تصير "مدرسه".

    العقد: تطبيق التوحيد مرتين يعطي النتيجة نفسها.
    """
    _require_text(text)
    stripped = strip_marks(text)
    out = []
    for ch in stripped:
        if ch in "أإآٱ":
            out.append("ا")
        elif ch == "ى":
            out.append("ي")
        elif ch == "ة":
            out.append("ه")
        else:
            out.append(ch)
    return "".join(out)


def compare_loose(a: str, b: str) -> bool:
    """يقارن نصين بعد التوحيد الكامل.

    العقد: النتيجة True تعني تطابق النسختين الموحّدتين حرفيًا.
    """
    _require_text(a)
    _require_text(b)
    return normalize_for_compare(a) == normalize_for_compare(b)
