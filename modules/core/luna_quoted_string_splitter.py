# -*- coding: utf-8 -*-
"""وحدة LUNA — قاطع النصوص المقتبسة (luna_quoted_string_splitter).

يقسم نصًا إلى كلمات على المسافات مع احترام علامات التنصيص المزدوجة:
ما بين علامتين يظل عنصرًا واحدًا ولو احتوى مسافات — تحليل خالص بلا
مكتبات خارجية.

العقد:
- علامة " تقلب وضع الاقتباس؛ وعلامات التنصيص نفسها لا تظهر في الناتج.
- الاقتباس غير المقفول في نهاية النص مرفوض برسالة عربية.
- العناصر الفارغة الناتجة عن مسافات متتالية تُحذف.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["QuotedSplitError", "QUOTE_MARK", "split_quoted", "has_unclosed_quote"]


class QuotedSplitError(ValueError):
    """خطأ قاطع المقتبس — الرسائل عربية للمستخدم."""


QUOTE_MARK = "\""


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise QuotedSplitError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def has_unclosed_quote(text: str) -> bool:
    """يفحص وجود اقتباس غير مقفول في النص.

    العقد: عدد فردي من علامات التنصيص يعني اقتباسًا مفتوحًا.
    """
    _require_text(text)
    return text.count(QUOTE_MARK) % 2 == 1


def split_quoted(text: str) -> List[str]:
    """يقسم النص إلى عناصر مع احترام المقاطع المقتبسة.

    أمثلة:
    - 'أ "كلمتان متجاورتان" ب' تعطي ["أ", "كلمتان متجاورتان", "ب"].
    - مسافات متعددة لا تولّد عناصر فارغة.

    العقد: الاقتباس غير المقفول يرفع QuotedSplitError؛ وعنصر مقتبس
    فارغ يُحذف؛ والترتيب يطابق ترتيب النص.
    """
    _require_text(text)
    if has_unclosed_quote(text):
        raise QuotedSplitError("علامة تنصيص غير مقفولة في النص")
    tokens: List[str] = []
    current = ""
    in_quotes = False
    for ch in text:
        if ch == QUOTE_MARK:
            in_quotes = not in_quotes
            continue
        if ch == " " and not in_quotes:
            if current:
                tokens.append(current)
                current = ""
            continue
        current += ch
    if current:
        tokens.append(current)
    return tokens
