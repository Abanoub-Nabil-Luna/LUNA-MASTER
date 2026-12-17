# -*- coding: utf-8 -*-
"""وحدة LUNA — توحيد علامات القوائم (luna_list_marker_normalizer).

يوحّد علامات التعداد النقطي في نصوص Markdown إلى الشرطة "-" القياسية:
النجمة "*" والنقطة "•" والشرطات الطويلة تُستبدل، مع حفظ الإزاحة
كما هي — بلا أي تغيير في نص البند نفسه.

العقد:
- العلامة المقبولة: محرف من ACCEPTED_MARKS متبوعًا بمسافة واحدة
  على الأقل؛ وبدون مسافة لا يعد بندًا ولا يُمسّ.
- الإزاحة بالمسافات تبقى كما هي؛ والجدولة في بادئة بند قائمة تصير
  مسافتين (مستوى تداخل واحد).
- الأسطر العادية والأرقام "1." لا تُمسّ أبدًا.
- نوع غير نصي يرفع ListMarkerError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["ListMarkerError", "CANONICAL_MARK", "ACCEPTED_MARKS", "is_list_line", "normalize_list_lines", "count_list_lines"]


class ListMarkerError(ValueError):
    """خطأ توحيد علامات القوائم — الرسائل عربية للمستخدم."""


CANONICAL_MARK = "-"

ACCEPTED_MARKS = frozenset("*•–—-")


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise ListMarkerError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def is_list_line(line: str) -> bool:
    """يفحص أن السطر بند قائمة بعلامة مقبولة ومسافة بعدها.

    العقد: البادئة (مسافات أو جدولة) تُتجاهل في الفحص؛ والعلامة بلا
    مسافة بعدها لا تكفي.
    """
    _require_text(line)
    stripped = line.lstrip(" \t")
    if len(stripped) < 2:
        return False
    return stripped[0] in ACCEPTED_MARKS and stripped[1] == " "


def normalize_list_lines(text: str) -> str:
    """يوحّد علامات بنود القوائم إلى الشرطة القياسية.

    أمثلة:
    - "* بند" تصير "- بند".
    - "  • فرعي" تصير "  - فرعي".

    العقد: فقط محرف العلامة يتغير؛ والإزاحة والنص يبقيان كما كانا؛
    والتطبيق مرتين يعطي النتيجة نفسها.
    """
    _require_text(text)
    if not text:
        return ""
    out_lines = []
    for line in text.split("\n"):
        if not is_list_line(line):
            out_lines.append(line)
            continue
        leading = len(line) - len(line.lstrip(" \t"))
        prefix = line[:leading]
        prefix = prefix.replace("\t", "  ")
        rest = line[leading:]
        normalized = CANONICAL_MARK + rest[1:]
        out_lines.append(prefix + normalized)
    return "\n".join(out_lines)


def count_list_lines(text: str) -> Dict[str, int]:
    """يعد بنود القوائم: أعلى مستوى والمتداخلة (ذات إزاحة).

    العقد: المجموع يساوي عدد الأسطر التي يقبلها is_list_line؛
    والسطر بإزاحة صفرية يعد top وإلا nested.
    """
    _require_text(text)
    top = 0
    nested = 0
    for line in text.split("\n"):
        if not is_list_line(line):
            continue
        if line.startswith(" ") or line.startswith("\t"):
            nested += 1
        else:
            top += 1
    return {"top": top, "nested": nested}
