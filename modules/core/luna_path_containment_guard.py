# -*- coding: utf-8 -*-
"""وحدة LUNA — حارس احتواء المسارات (luna_path_containment_guard).

يفحص مسارًا نسبيًا نصيًا: هل يبقى داخل الجذر أم يحاول الهروب بمسار
مطلق أو محرك أقراص أو UNC أو "نقطتين"؟ ويوحّد الفواصل إلى شرطة مائلة
عادية — كل ذلك بمنطق نصي خالص دون لمس نظام الملفات.

العقد:
- المسار الفارغ أو غير النصي مرفوض برسالة عربية من PathGuardError.
- الهروب: بادئة مطلقة "/" أو محرك "X:" أو UNC أو أي مقطع "..".
- التوحيد: فواصل مائلة معاكسة تصير عادية، وتزال مقاطع "." وزائدي
  الفواصل، بلا أي تغيير في مقاطع الاسم نفسها.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا عمليات نظام.
"""

from typing import List

__all__ = ["PathGuardError", "BACKSLASH", "normalize_rel_path", "escape_reasons", "is_contained"]


class PathGuardError(ValueError):
    """خطأ حارس المسارات — الرسائل عربية للمستخدم."""


# الشرطة المائلة المعاكسة تُبنى هنا لتجنّب الحروف الهاربة في المصدر.
BACKSLASH = "\\"


def _require_text(path) -> None:
    """يرفض أي نوع غير نصي أو نصًا فارغًا برسالة عربية."""
    if not isinstance(path, str):
        raise PathGuardError("المسار يجب أن يكون نصًا، ووصل: " + type(path).__name__)
    if path == "":
        raise PathGuardError("المسار لا يمكن أن يكون فارغًا")


def normalize_rel_path(path: str) -> str:
    """يوحّد الفواصل ويزيل مقاطع النقطة الحالية والفواصل الزائدة.

    أمثلة:
    - مسار يبدأ بنقطة وفواصل معاكسة يصير "docs/a.md".
    - "a//b/./c" تصير "a/b/c".

    العقد: الناتج بلا شرطة بادئة ولا لاحقة؛ ولا يحتوي أي مقطع "."؛
    ومقاطع ".." تبقى ظاهرة لتكشفها escape_reasons.
    """
    _require_text(path)
    unified = path.replace(BACKSLASH, "/")
    parts = [part for part in unified.split("/") if part != "" and part != "."]
    return "/".join(parts)


def escape_reasons(path: str) -> List[str]:
    """يعرض أسباب الهروب المحتملة من الجذر إن وجدت.

    العقد: "absolute" لبادئة الشرطة؛ و"drive" لنمط محرك الأقراص؛
    و"unc" لبادئة شرطتين معاكسة؛ و"dotdot" لأي مقطع ".."؛ والقائمة
    فارغة تعني أن المسار محتوى.
    """
    _require_text(path)
    reasons: List[str] = []
    if path.startswith("/"):
        reasons.append("absolute")
    if path.startswith(BACKSLASH + BACKSLASH):
        reasons.append("unc")
    if len(path) >= 2 and path[1] == ":" and path[0].isalpha():
        reasons.append("drive")
    normalized = normalize_rel_path(path)
    for part in normalized.split("/"):
        if part == "..":
            reasons.append("dotdot")
            break
    return reasons


def is_contained(path: str) -> bool:
    """يحكم: هل المسار نسبي محتوى داخل الجذر؟

    العقد: النتيجة True تعني أن escape_reasons فارغة وأن التوحيد
    يعيد مسارًا غير فارغ.
    """
    _require_text(path)
    if escape_reasons(path):
        return False
    return normalize_rel_path(path) != ""
