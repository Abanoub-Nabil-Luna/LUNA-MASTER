# -*- coding: utf-8 -*-
"""وحدة LUNA — تنقية أسماء ملفات التصدير (luna_export_filename_sanitizer).

تحوّل اسم ملف يأتي من مستخدم أو من نص حر إلى اسم ملف آمن لـ Windows:
تعويض المحارف الممنوعة، رفض الأسماء المحجوزة (CON، PRN، COM1...)،
إزالة النقاط والمسافات الطرفية، وقص الطول الزائد بحد صريح.

العقد:
- المدخلات: نص الاسم وحد طول صحيح؛ لا ساعة ولا عشوائية ولا إدخال/إخراج.
- الناتج حتمي: نفس المدخل والمعاملات تعطي نفس الاسم النظيف دائمًا.
- نوع غير نصي أو حد طول غير صحيح أو اسم يفرغ بعد التنظيف ترفعه
  FilenameError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا عمليات نظام ولا ملفات.
"""

from typing import Dict, Union

__all__ = ["FilenameError", "BACKSLASH", "FORBIDDEN_CHARS", "RESERVED_NAMES",
           "sanitize_filename", "sanitize_report", "is_safe_filename"]


class FilenameError(ValueError):
    """خطأ قواعد أسماء الملفات — الرسائل عربية للمستخدم."""


# الشرطة المائلة المعاكسة تُبنى هنا لتجنّب الحروف الهاربة في المصدر.
BACKSLASH = "\\"

# محارف ممنوعة في أسماء ملفات Windows.
FORBIDDEN_CHARS = "/:*?<>|" + BACKSLASH

# أسماء محجوزة في Windows تُفحص بحالة غير حساسة قبل أول نقطة.
RESERVED_NAMES = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + ["COM" + str(i) for i in range(1, 10)]
    + ["LPT" + str(i) for i in range(1, 10)]
)


def _require_text(name) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(name, str):
        raise FilenameError("اسم الملف يجب أن يكون نصًا، ووصل من نوع غير صالح: " + type(name).__name__)


def _require_max_len(max_len) -> None:
    """يفرض حداً صحيحاً بين 1 و255."""
    if not isinstance(max_len, int) or isinstance(max_len, bool):
        raise FilenameError("حد الطول يجب أن يكون عددًا صحيحًا")
    if max_len < 1 or max_len > 255:
        raise FilenameError("حد الطول يجب أن يكون بين 1 و255، ووصل: " + str(max_len))


def _clean(name: str) -> str:
    """يطبق خطوات التنقية بالترتيب: تعويض المحارف ثم تشذيب الأطراف."""
    out = []
    replaced = 0
    for ch in name:
        if ch in FORBIDDEN_CHARS or ord(ch) < 32:
            out.append("_")
            replaced += 1
        else:
            out.append(ch)
    cleaned = "".join(out).strip()
    return cleaned, replaced


def sanitize_filename(name: str, max_len: int = 120) -> str:
    """يعيد اسم ملف آمنًا جاهزًا للاستخدام على القرص.

    أمثلة:
    - "تقرير: نهائي?.pdf" تصير "تقرير_ نهائي_.pdf".
    - "CON.txt" تصير "_CON.txt" لأن الاسم محجوز.

    العقد: الناتج خالٍ من FORBIDDEN_CHARS ومحارف التحكم، لا يبدأ باسم
    محجوز، بلا نقاط أو مسافات طرفية، وطوله ≤ max_len؛ والاسم الذي
    يفرغ بعد التنظيف مرفوض.
    """
    _require_text(name)
    _require_max_len(max_len)
    cleaned, _replaced = _clean(name)
    base = cleaned.split(".", 1)[0].upper() if cleaned else ""
    if base in RESERVED_NAMES:
        cleaned = "_" + cleaned
    cleaned = cleaned.rstrip(". ")
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip(". ")
    if not cleaned:
        raise FilenameError("اسم الملف فارغ بعد التنقية — لا يمكن التصدير به")
    return cleaned


def sanitize_report(name: str, max_len: int = 120) -> Dict[str, Union[int, bool]]:
    """يعرض تقرير ما فعله التنقية: عدد الاستبدالات والأعلام.

    العقد: التقرير حتمي، وcleaned فيه يساوي sanitize_filename بالمعاملات
    نفسها، ومجموع الأعلام يفسر كل تغيير حدث.
    """
    _require_text(name)
    _require_max_len(max_len)
    before = len(name)
    cleaned, replaced = _clean(name)
    base = cleaned.split(".", 1)[0].upper() if cleaned else ""
    reserved = base in RESERVED_NAMES
    final = sanitize_filename(name, max_len)
    return {
        "cleaned": final,
        "original_len": before,
        "cleaned_len": len(final),
        "forbidden_replaced": replaced,
        "reserved_pinned": reserved,
        "trimmed_end": name != name.strip() or name != name.rstrip(". ") or final != final + "",
        "truncated": len(final) < before and len(name) > max_len,
    }


def is_safe_filename(name: str, max_len: int = 120) -> bool:
    """يفحص أن الاسم آمن أصلًا ولا يحتاج أي تعديل.

    العقد: النتيجة True تعني أن sanitize_filename يعيد الاسم نفسه بالضبط.
    """
    _require_text(name)
    _require_max_len(max_len)
    try:
        return sanitize_filename(name, max_len) == name
    except FilenameError:
        return False

