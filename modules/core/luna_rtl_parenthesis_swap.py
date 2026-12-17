# -*- coding: utf-8 -*-
"""وحدة LUNA — تبديل الأقواس للعرض العربي (luna_rtl_parenthesis_swap).

في السياق العربي (RTL) تُعرض الأقواس معكوسة بصريًا؛ هذه الوحدة تبدّل
أزواج الأقواس () و[] و{} تبادليًا في النص، وتعد الأزواج وتحكم على
توازن الأقواس الدائرية — معالجة نصية خالصة.

العقد:
- التبديل تبادلي كامل: تطبيقه مرتين يعيد النص الأصلي.
- زوايا <> لا تُبادَل إطلاقًا (حماية للنصوص التقنية).
- التوازن على الأقواس الدائرية فقط: عدّاد لا يقبل تحت الصفر وينتهي
  عند الصفر.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["ParenSwapError", "SWAP_TABLE", "swap_parens", "count_brackets", "parens_balanced"]


class ParenSwapError(ValueError):
    """خطأ تبديل الأقواس — الرسائل عربية للمستخدم."""


SWAP_TABLE = {
    "(": ")",
    ")": "(",
    "[": "]",
    "]": "[",
    "{": "}",
    "}": "{",
}


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise ParenSwapError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def swap_parens(text: str) -> str:
    """يبادل كل قوس بزميله من جدول التبديل.

    أمثلة:
    - "(نص)" تصير ")نص(".
    - "قائمة [أ]" تصير "قائمة ]أ[".

    العقد: المحارف غير الموجودة في الجدول تبقى كما هي؛ والتطبيق مرتين
    يعيد النص الأصلي حرفيًا.
    """
    _require_text(text)
    out = []
    for ch in text:
        out.append(SWAP_TABLE.get(ch, ch))
    return "".join(out)


def count_brackets(text: str) -> Dict[str, int]:
    """يعد محارف الأقواس الستة في النص.

    العقد: المفاتيح الستة تظهر دائمًا حتى لو كان عدّها صفرًا؛ ومجموع
    القيم = عدد محارف الأقواس في النص.
    """
    _require_text(text)
    counts: Dict[str, int] = {mark: 0 for mark in SWAP_TABLE}
    for ch in text:
        if ch in counts:
            counts[ch] += 1
    return counts


def parens_balanced(text: str) -> bool:
    """يحكم توازن الأقواس الدائرية () في النص.

    العقد: أي إغلاق قبل فتح يكسر التوازن؛ والفهو غير المغلق يكسره
    أيضًا؛ والنص بلا أقواس متوازن.
    """
    _require_text(text)
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0
