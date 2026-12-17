# -*- coding: utf-8 -*-
"""وحدة LUNA — مرشح ASCII الخالص (luna_ascii_only_filter).

يحتفظ بالمحارف ASCII فقط ويقيس نسبة ASCII في النص — نصوص خالصة
بدون ترميزات خارجية.

العقد:
- المحرف ASCII: ترتيبه 0..127؛ وما فوق يُحذف من المخرج.
- النسبة = عدد محارف ASCII ÷ الطول الكلي، مقرّبة إلى منزلتين؛
  والنص الفارغ نسبته 1.0 بالاصطلاح الموثق.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["AsciiFilterError", "keep_ascii", "ascii_ratio"]


class AsciiFilterError(ValueError):
    """خطأ مرشح ASCII — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise AsciiFilterError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def keep_ascii(text: str) -> str:
    """يحذف كل محرف غير ASCII من النص.

    أمثلة:
    - "أبc" تعطي "c"، و"مرحبا!" تعطي "!".

    العقد: الترتيب والفراغات ASCII تبقى كما هي؛ وحتمية كاملة.
    """
    _require_text(text)
    output: list = []
    for char in text:
        if ord(char) < 128:
            output.append(char)
    return "".join(output)


def ascii_ratio(text: str) -> float:
    """يعيد نسبة محارف ASCII إلى الطول الكلي.

    أمثلة:
    - "أa" تعطي 0.5، والنص الفارغ يعطي 1.0.

    العقد: التقريب إلى منزلتين؛ والنص الفارغ 1.0 بالاصطلاح.
    """
    _require_text(text)
    if text == "":
        return 1.0
    ascii_count = 0
    for char in text:
        if ord(char) < 128:
            ascii_count += 1
    return round(ascii_count / len(text), 2)
