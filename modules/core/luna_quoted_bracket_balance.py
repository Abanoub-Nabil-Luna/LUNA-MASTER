# -*- coding: utf-8 -*-
"""وحدة LUNA — توازن الأقواس مع الاقتباس (luna_quoted_bracket_balance).

يفحص توازن الأقواس () و[] مع تجاهل كل ما بين علامتي اقتباس
"..." — نصوص خالصة.

العقد:
- ما بين زوج اقتباس مزدوج " يُتجاهل حرفيًا (لا يُحسب قوسًا).
- عمق الأقواس الدائرية والمربعة يُتتبع منفصلًا؛ والنهاية بعمق
  صفر في الاثنين تعني متوازنًا.
- الإغلاق قبل الفتح يرفض فورًا برسالة عربية.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["BracketBalanceError", "is_bracket_balanced"]


class BracketBalanceError(ValueError):
    """خطأ توازن الأقواس — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise BracketBalanceError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def is_bracket_balanced(text: str) -> bool:
    """يفحص توازن الأقواس متجاهلًا ما بين الاقتباسات.

    أمثلة:
    - "قال (مرحبا) [تم]" متوازن، و"(واحد" أعوج، و"نص ("غيره(") سليم".

    العقد: الاقتباس يبدأ وينتهي بـ " داخل النص؛ والاقتباس غير
    المغلق يجعل ما بعده كله مقتبسًا.
    """
    _require_text(text)
    round_depth = 0
    square_depth = 0
    in_quotes = False
    for char in text:
        if char == '"':
            in_quotes = not in_quotes
            continue
        if in_quotes:
            continue
        if char == "(":
            round_depth += 1
        elif char == ")":
            round_depth -= 1
            if round_depth < 0:
                return False
        elif char == "[":
            square_depth += 1
        elif char == "]":
            square_depth -= 1
            if square_depth < 0:
                return False
    return round_depth == 0 and square_depth == 0
