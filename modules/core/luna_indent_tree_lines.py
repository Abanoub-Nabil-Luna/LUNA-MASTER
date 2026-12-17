# -*- coding: utf-8 -*-
"""وحدة LUNA — أسطر شجرة بمسافات بادئة (luna_indent_tree_lines).

يحوّل قائمة عقد بمستويات عمق إلى أسطر شجرة نصية بمسافات بادئة
حرفية — نصوص خالصة بلا واجهات.

العقد:
- سطر العقد = مسافتان لكل مستوى عمق، ثم "- "، ثم نص العقد.
- العمق عدد صحيح من 0 إلى 8 حصرًا؛ وما خارجه مرفوض برسالة عربية
  تذكر النطاق.
- النص غير النصي أو الفارغ مرفوض؛ والإدخال قائمة أزواج (عمق، نص).
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["IndentTreeError", "MAX_DEPTH", "render_tree_lines"]


class IndentTreeError(ValueError):
    """خطأ أسطر الشجرة — الرسائل عربية للمستخدم."""


MAX_DEPTH = 8


def _require_nodes(nodes) -> None:
    """يفرض قائمة أزواج (عمق، نص) صالحة."""
    if not isinstance(nodes, (list, tuple)):
        raise IndentTreeError("العقد يجب أن تكون قائمة")
    for item in nodes:
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise IndentTreeError("كل عقدة يجب أن تكون زوجًا (العمق، النص)")
        depth, text = item
        if isinstance(depth, bool) or not isinstance(depth, int):
            raise IndentTreeError("العمق يجب أن يكون عددًا صحيحًا")
        if depth < 0 or depth > MAX_DEPTH:
            raise IndentTreeError("العمق خارج النطاق 0.." + str(MAX_DEPTH) + "، ووصل: " + str(depth))
        if not isinstance(text, str) or text == "":
            raise IndentTreeError("نص العقدة يجب أن يكون نصًا غير فارغ")


def render_tree_lines(nodes: List[Tuple[int, str]]) -> List[str]:
    """يرسم أسطر الشجرة بمسافات بادئة حسب العمق.

    أمثلة:
    - [(0, "جذر"), (1, "فرع")] تعطي ["- جذر", "  - فرع"].

    العقد: الترتيب كما ورد في الإدخال حصرًا؛ ولا فرز ولا إعادة
    ترقيم.
    """
    _require_nodes(nodes)
    lines: List[str] = []
    for depth, text in nodes:
        lines.append("  " * depth + "- " + text)
    return lines
