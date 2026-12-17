# -*- coding: utf-8 -*-
"""luna_apostrophe_pair_check — مدقق اقتران الفواصل العلوية لنظام LUNA.

يفحص النصوص المقتبسة كشفًا للفواصل العلوية غير المقترنة قبل عرضها
في التقارير والوثائق، مع إحصاء لكل نوع.

العقد:
1. المحارف المعنية: المستقيم ' (U+0027)، والطباعيان \u2018 (فاتح) و\u2019 (مغلق).
2. check_apostrophe_pairs تستقبل نصًا وتعيد قائمة رسائل عربية:
   - عدد المستقيم الفردي: "الفواصل المستقيمة غير المزدوجة".
   - أي \u2019 بلا \u2018 مفتوح قبله: "مغلق بلا فاتح" مع الموضع (1-based).
   - أي \u2018 يبقى بلا مُغلق: "فاتح بلا مُغلق" مع الموضع.
3. الرسائل بترتيب المسح ثم فواتح النهاية المتبقية؛ الموضع فهرس المحرف + 1.
4. اقتران المستقيم بالعدد الزوجي فقط: القاعدة عدّية بلا تمييز اقتباس/اختصار
   (حد معروف بصدق: "don't" يُحسب فرديًا فيُبلَّغ عنه).
5. apostrophe_stats تعيد قاموسًا: straight وleft_single وright_single بالأعداد.
6. النص الفارغ: قائمة فارغة وأصفار. أي نوع غير str يرفع
   ApostrophePairError (فئة فرعية من ValueError) برسالة عربية.
7. الدوال نقية: لا حالة خارجية ولا طباعة.
"""

from __future__ import annotations

__all__ = ["ApostrophePairError", "apostrophe_stats", "check_apostrophe_pairs"]

_STRAIGHT = "'"
_LEFT = "\u2018"
_RIGHT = "\u2019"


class ApostrophePairError(ValueError):
    """خطأ في مدخلات مدقق اقتران الفواصل العلوية."""


def check_apostrophe_pairs(text):
    """كشف الفواصل العلوية غير المقترنة برسائل عربية مرقمة بالمواضع."""
    if not isinstance(text, str):
        raise ApostrophePairError("المدخل يجب أن يكون نصًا (str).")
    issues = []
    stack = []
    straight_count = 0
    for i, ch in enumerate(text):
        if ch == _STRAIGHT:
            straight_count += 1
        elif ch == _LEFT:
            stack.append(i + 1)
        elif ch == _RIGHT:
            if stack:
                stack.pop()
            else:
                issues.append(
                    "الموضع {0}: فاصل طباعي مغلق بلا فاتح.".format(i + 1)
                )
    if straight_count % 2 == 1:
        issues.append(
            "الفواصل المستقيمة غير المزدوجة: عدد فردي ({0}).".format(straight_count)
        )
    for pos in stack:
        issues.append("الموضع {0}: فاتح بلا مُغلق.".format(pos))
    return issues


def apostrophe_stats(text):
    """إحصاء أنواع الفواصل العلوية في النص."""
    if not isinstance(text, str):
        raise ApostrophePairError("المدخل يجب أن يكون نصًا (str).")
    return {
        "straight": text.count(_STRAIGHT),
        "left_single": text.count(_LEFT),
        "right_single": text.count(_RIGHT),
    }
