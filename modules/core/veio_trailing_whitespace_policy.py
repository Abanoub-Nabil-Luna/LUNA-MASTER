# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة المسافات الطرفية (veio_trailing_whitespace_policy).

تكشف المسافات والجدوال الزائدة في نهاية كل سطر وتشذيبها، مع إحصاء
دقيق لعدد الأسطر المصابة وأطول ذيل أُزيل.

العقد:
- السطر المصاب هو الذي يتغير عند شذيب مسافاته الطرفية فقط
  (المسافات والجدوال في الوسط لا تُمسّ).
- السطر ذو مسافات فقط يعد مصابًا كامل الذيل.
- نوع غير نصي يرفع TrailingWsError برسالة عربية.
- النص الفارغ سليم دائمًا بلا مخالفات.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["TrailingWsError", "find_trailing_lines", "strip_trailing", "strip_with_stats"]


class TrailingWsError(ValueError):
    """خطأ سياسة المسافات الطرفية — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(text, str):
        raise TrailingWsError("النص يجب أن يكون من نوع str، ووصل: " + type(text).__name__)


def find_trailing_lines(text: str) -> List[int]:
    """يعرض أرقام الأسطر (تبدأ من 1) ذات مسافات أو جدوال طرفية.

    العقد: الأرقام صاعدة بلا تكرار؛ والنص النظيف يعطي قائمة فارغة.
    """
    _require_text(text)
    numbers: List[int] = []
    for number, line in enumerate(text.split("\n"), start=1):
        if line != line.rstrip(" \t"):
            numbers.append(number)
    return numbers


def strip_trailing(text: str) -> str:
    """يشذب المسافات والجدوال الطرفية من كل سطر.

    العقد: الناتج يمر في find_trailing_lines بقائمة فارغة؛ ولا يتغير
    عدد الأسطر ولا محتوى كل سطر إلا ذيله.
    """
    _require_text(text)
    return "\n".join(line.rstrip(" \t") for line in text.split("\n"))


def strip_with_stats(text: str) -> Dict[str, object]:
    """يشذب ويعرض إحصاء: عدد الأسطر المصابة وأطول ذيل أُزيل.

    العقد: offending يساوي طول find_trailing_lines(text)؛ وlongest_run
    صفر للنص النظيف؛ والنص الناتج يساوي strip_trailing(text).
    """
    _require_text(text)
    lines = text.split("\n")
    longest = 0
    for line in lines:
        removed = len(line) - len(line.rstrip(" \t"))
        if removed > longest:
            longest = removed
    return {
        "text": "\n".join(line.rstrip(" \t") for line in lines),
        "offending": len(find_trailing_lines(text)),
        "longest_run": longest,
    }
