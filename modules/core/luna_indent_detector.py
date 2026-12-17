# -*- coding: utf-8 -*-
"""luna_indent_detector — كاشف نمط المسافة البادئة لنظام LUNA.

يكتشف أسلوب الإزاحة في نص (مسافات أم جدولة، وبأي عرض) قبل إعادة
التنسيق أو اللصق، لتفادي خلط الأنماط.

العقد:
1. الأسطر الفارغة أو ذات المسافات فقط تُتجاهل تمامًا.
2. بادئة السطر هي كل محارف المسافات قبل أول محرف آخر؛ سطر بادئته تحوي
   جدولة يُصنَّف سطر جدولة ولو خلط مسافات، وإلا وبادئته مسافات فقط
   فهو سطر مسافات بعرض طول البادئة.
3. detect_indent تعيد قاموسًا: style من "spaces"/"tabs"/"none"،
   width القاسم المشترك الأكبر لأسطر المسافات (0 إن لا وجود)،
   mixed صحيح فقط إن اختلط السطران.
4. عند التعادل أو غلبة المسافات يكون الأسلوب "spaces"؛ بغلبة الجدولة "tabs".
5. لا بادئات إطلاقًا: {"style": "none", "width": 0, "mixed": False}.
6. أي نوع غير str يرفع IndentDetectorError (فئة فرعية من ValueError)
   برسالة عربية. الدالة نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

from math import gcd

__all__ = ["IndentDetectorError", "detect_indent"]


class IndentDetectorError(ValueError):
    """خطأ في مدخلات كاشف المسافة البادئة."""


def detect_indent(text):
    """كشف أسلوب الإزاحة وعرضها ووجود خلط في النص."""
    if not isinstance(text, str):
        raise IndentDetectorError("المدخل يجب أن يكون نصًا (str).")
    space_widths = []
    tab_lines = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        indent = line[: len(line) - len(line.lstrip())]
        if "\t" in indent:
            tab_lines += 1
        elif indent:
            space_widths.append(len(indent))
    has_spaces = bool(space_widths)
    has_tabs = tab_lines > 0
    if not has_spaces and not has_tabs:
        return {"style": "none", "width": 0, "mixed": False}
    if has_spaces and has_tabs:
        mixed = True
        style = "tabs" if tab_lines > len(space_widths) else "spaces"
    else:
        mixed = False
        style = "tabs" if has_tabs else "spaces"
    width = 0
    if has_spaces:
        width = space_widths[0]
        for w in space_widths[1:]:
            width = gcd(width, w)
    return {"style": style, "width": width, "mixed": mixed}
