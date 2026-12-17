# -*- coding: utf-8 -*-
"""وحدة LUNA — مضغوط الأسطر الفارغة (luna_blank_line_compactor).

يضغط تتابعات الأسطر الفارغة (أو ذات الفراغات فقط) إلى حد أقصى
محدد، ويعد ما حُذف — قاعدة تنسيق مستندات نصية بلا أي لمس للمحتوى.

العقد:
- السطر الفارغ هو الذي لا يحوي سوى مسافات وجدوال أو لا شيء.
- الحد الأقصى عدد صحيح ≥ 0؛ والصفر يعني حذف كل الأسطر الفارغة.
- عدد الأسطر الكلي قبل وبعد يظل متسقًا مع ما أُزيل في الإحصاء.
- نوع غير نصي أو حد سالب يرفع BlankLineError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["BlankLineError", "compact_blank_lines", "compact_with_stats", "is_compacted"]


class BlankLineError(ValueError):
    """خطأ مضغوط الأسطر الفارغة — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise BlankLineError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def _require_limit(limit) -> None:
    """يفرض حدًا صحيحًا غير سالب."""
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise BlankLineError("الحد الأقصى يجب أن يكون عددًا صحيحًا")
    if limit < 0:
        raise BlankLineError("الحد الأقصى لا يمكن أن يكون سالبًا، ووصل: " + str(limit))


def _is_blank(line: str) -> bool:
    """يفحص أن السطر فارغ أو فراغي بالكامل."""
    return line.strip(" \t") == ""


def compact_blank_lines(text: str, max_consecutive: int = 2) -> str:
    """يضغط تتابعات الأسطر الفارغة إلى الحد الأقصى.

    أمثلة:
    - أربعة أسطر فارغة متتالية بحد 2 تصير سطرين فارغين.
    - بحد 0 يزول كل السطر الفارغ بين الفقرات.

    العقد: لا يظهر في الناتج تتابع فارغ أطول من الحد؛ والنص بلا
    تتابعات يبقى كما هو.
    """
    _require_text(text)
    _require_limit(max_consecutive)
    if not text:
        return ""
    out_lines = []
    blank_run = 0
    for line in text.split("\n"):
        if _is_blank(line):
            blank_run += 1
            if blank_run <= max_consecutive:
                out_lines.append(line)
        else:
            blank_run = 0
            out_lines.append(line)
    return "\n".join(out_lines)


def compact_with_stats(text: str, max_consecutive: int = 2) -> Dict[str, object]:
    """يضغط ويعرض عدد الأسطر الفارغة المزالة.

    العقد: removed يساوي فرق عدد الأسطر الكلي قبل وبعد؛ والناتج يساوي
    compact_blank_lines بالمعاملات نفسها.
    """
    _require_text(text)
    _require_limit(max_consecutive)
    before = len(text.split("\n"))
    compacted = compact_blank_lines(text, max_consecutive)
    after = len(compacted.split("\n"))
    return {"text": compacted, "removed": before - after}


def is_compacted(text: str, max_consecutive: int = 2) -> bool:
    """يفحص أن النص مضغوط أصلًا ضمن الحد.

    العقد: النتيجة True تعني أن compact_blank_lines يعيد النص نفسه.
    """
    _require_text(text)
    _require_limit(max_consecutive)
    return compact_blank_lines(text, max_consecutive) == text
