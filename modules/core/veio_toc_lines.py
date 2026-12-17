# -*- coding: utf-8 -*-
"""وحدة VEIO — أسطر فهرس المحتويات (veio_toc_lines).

يبني أسطر فهرس من قائمة عناوين بمستويات 1..6 بمسافات بادئة لكل
مستوى — نصوص خالصة بلا واجهات.

العقد:
- سطر العنوان = مسافتان لكل (المستوى - 1)، ثم "- "، ثم نص
  العنوان؛ والمستوى 1 بلا مسافات.
- المستوى عدد صحيح ضمن 1..6؛ وخارجه أو النص الفارغ مرفوض
  برسالة عربية.
- الترتيب كما ورد في الإدخال حصرًا؛ ولا فرز ولا ترقيم.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["TocLinesError", "MIN_LEVEL", "MAX_LEVEL", "toc_lines"]


class TocLinesError(ValueError):
    """خطأ أسطر الفهرس — الرسائل عربية للمستخدم."""


MIN_LEVEL = 1
MAX_LEVEL = 6


def _require_headings(headings) -> None:
    """يفرض قائمة أزواج (مستوى، نص) صالحة."""
    if not isinstance(headings, (list, tuple)):
        raise TocLinesError("العناوين يجب أن تكون قائمة")
    for item in headings:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise TocLinesError("كل عنوان يجب أن يكون زوجًا (المستوى، النص)")
        level, text = item
        if isinstance(level, bool) or not isinstance(level, int):
            raise TocLinesError("المستوى يجب أن يكون عددًا صحيحًا")
        if level < MIN_LEVEL or level > MAX_LEVEL:
            raise TocLinesError("المستوى خارج النطاق 1..6، ووصل: " + str(level))
        if not isinstance(text, str) or text == "":
            raise TocLinesError("نص العنوان يجب أن يكون نصًا غير فارغ")


def toc_lines(headings: List[Tuple[int, str]]) -> List[str]:
    """يبني أسطر الفهرس بمسافات بادئة حسب المستوى.

    أمثلة:
    - [(1, "مقدمة"), (2, "الأهداف")] تعطي ["- مقدمة", "  - الأهداف"].

    العقد: المسافة البادئة = مسافتان لكل مستوى فوق الأول؛
    والترتيب كما ورد.
    """
    _require_headings(headings)
    lines: List[str] = []
    for level, text in headings:
        lines.append("  " * (level - 1) + "- " + text)
    return lines
