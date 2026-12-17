# -*- coding: utf-8 -*-
"""وحدة LUNA — قصّ التشكيل العربي (luna_tashkeel_stripper).

تعمل على النص العربي لإزالة علامات التشكيل (الفتحة والضمة والكسرة والسكون
والشدّة والتنوين وغيرها) مع إبقاء الحروف كما هي، لأغراض البحث والمطابقة
وتوحيد المقارنات النصية.

العقد:
- المدخل نص واحد (str)؛ لا ساعة ولا عشوائية ولا إدخال/إخراج ولا شبكة.
- الناتج حتمي: نفس المدخل يعطي نفس المخرج دائمًا.
- القيم غير النصية ترفع TashkeelError برسالة عربية واضحة.
- النص الفارغ مسموح: الناتج نص فارغ بدون أخطاء.
- offscreen بالكامل: بلا واجهات ولا عمليات نظام ولا ملفات.
"""

from typing import Dict, List

__all__ = ["TashkeelError", "TASHKEEL_MARKS", "strip_tashkeel", "strip_stats", "has_tashkeel", "strip_positions"]


class TashkeelError(ValueError):
    """خطأ قواعد التشكيل — الرسائل عربية للمستخدم."""


# علامات التشكيل القياسية: تنوين وحركات وشدة وسكون ومدّات صغيرة.
TASHKEEL_MARKS = frozenset("ًٌٍَُِّْٰٕٓٔ")


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise TashkeelError("المدخل يجب أن يكون نصًا، ووصل من نوع غير صالح: " + type(text).__name__)


def strip_tashkeel(text: str) -> str:
    """يزيل كل علامات التشكيل من النص ويُبقي الحروف والأرقام والمسافات.

    أمثلة:
    - "مُحَمَّد" تصير "محمد".
    - النص بلا تشكيل يعود كما هو حرفيًا.

    العقد: الناتج لا يحتوي أي حرف من TASHKEEL_MARKS، وطوله = طول المدخل
    ناقص عدد العلامات المزالة.
    """
    _require_text(text)
    if not text:
        return ""
    return "".join(ch for ch in text if ch not in TASHKEEL_MARKS)


def strip_stats(text: str) -> Dict[str, int]:
    """يعرض إحصاء القص: الطول قبل وبعد وعدد العلامات المزالة.

    العقد: before - after = removed؛ وafter يساوي طول strip_tashkeel(text).
    """
    _require_text(text)
    cleaned = strip_tashkeel(text)
    return {
        "before": len(text),
        "after": len(cleaned),
        "removed": len(text) - len(cleaned),
    }


def has_tashkeel(text: str) -> bool:
    """يفحص وجود أي علامة تشكيل في النص.

    العقد: النتيجة تساوي (strip_stats(text)["removed"] > 0).
    """
    _require_text(text)
    return any(ch in TASHKEEL_MARKS for ch in text)


def strip_positions(text: str) -> Dict[str, object]:
    """يعيد النص المنقّح مع فهارس العلامات المزالة (فهارس صفرية في الأصل).

    العقد: عدد المواضع = removed من strip_stats؛ وكل موضع يشير لحرف
    من TASHKEEL_MARKS في النص الأصلي؛ والمواضع تصاعدية بلا تكرار.
    """
    _require_text(text)
    removed: List[int] = []
    for index, ch in enumerate(text):
        if ch in TASHKEEL_MARKS:
            removed.append(index)
    return {"text": strip_tashkeel(text), "positions": removed}

