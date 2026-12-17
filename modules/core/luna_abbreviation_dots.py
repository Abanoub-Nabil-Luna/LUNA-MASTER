# -*- coding: utf-8 -*-
"""وحدة LUNA — تطبيع نقاط الاختصار (luna_abbreviation_dots).

يوحّد سلاسل النقاط الطويلة في النص إلى محرف القطع "…" حسب قواعد
حرفية — نصوص خالصة بلا شبكة.

العقد:
- ثلاث نقاط ASCII أو أكثر تتحول إلى محرف "…" واحد.
- نقطة أو نقطتان تبقيان كما هما (لا مساس بالاختصارات).
- محرف "…" الموجود يبقى كما هو، وعدّاده بالدالة المخصصة.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["AbbrevDotsError", "ELLIPSIS_CHAR", "normalize_ellipsis", "ellipsis_count"]


class AbbrevDotsError(ValueError):
    """خطأ تطبيع نقاط الاختصار — الرسائل عربية للمستخدم."""


ELLIPSIS_CHAR = "…"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise AbbrevDotsError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def normalize_ellipsis(text: str) -> str:
    """يطبّع سلاسل النقاط إلى محرف قطع واحد.

    أمثلة:
    - "انتظر..." تعطي "انتظر…" و"ا.." تبقى "ا..".

    العقد: حتمية تمامًا؛ والنقطة الواحدة أو الثنائية لا تلمس.
    """
    _require_text(text)
    output: list = []
    run = 0
    for char in text:
        if char == ".":
            run += 1
            continue
        if run >= 3:
            output.append(ELLIPSIS_CHAR)
        elif run > 0:
            output.append("." * run)
        run = 0
        output.append(char)
    if run >= 3:
        output.append(ELLIPSIS_CHAR)
    elif run > 0:
        output.append("." * run)
    return "".join(output)


def ellipsis_count(text: str) -> int:
    """يعدّ محارف القطع في النص.

    أمثلة:
    - "أ… ب…" تعطي 2.

    العقد: العدد صحيح غير سالب حتمي.
    """
    _require_text(text)
    return text.count(ELLIPSIS_CHAR)
