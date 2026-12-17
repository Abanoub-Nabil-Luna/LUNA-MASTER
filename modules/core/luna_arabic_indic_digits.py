# -*- coding: utf-8 -*-
"""وحدة LUNA — الأرقام العربية-الهندية (luna_arabic_indic_digits).

تحويل حتمي بين الأرقام ASCII والأرقام العربية-الهندية عبر جدول
نصي مكتوب حرفيًا — بلا توليد ولا شبكة.

العقد:
- الجدول: "0123456789" يقابل "٠١٢٣٤٥٦٧٨٩" موضعيًا.
- المحارف غير الرقمية تبقى كما هي في الاتجاهين.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DigitsError", "DIGITS_ASCII", "DIGITS_ARABIC", "to_arabic_digits", "to_ascii_digits", "has_arabic_digits"]


class DigitsError(ValueError):
    """خطأ تحويل الأرقام — الرسائل عربية للمستخدم."""


DIGITS_ASCII = "0123456789"
DIGITS_ARABIC = "٠١٢٣٤٥٦٧٨٩"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise DigitsError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def to_arabic_digits(text: str) -> str:
    """يحوّل الأرقام ASCII إلى أرقام عربية-هندية.

    أمثلة:
    - "2026" تعطي "٢٠٢٦"، و"سنة 2026" تعطي "سنة ٢٠٢٦".

    العقد: حتمية تمامًا؛ وغير الأرقام لا يُمس.
    """
    _require_text(text)
    output: list = []
    for char in text:
        index = DIGITS_ASCII.find(char)
        output.append(DIGITS_ARABIC[index] if index >= 0 else char)
    return "".join(output)


def to_ascii_digits(text: str) -> str:
    """يحوّل الأرقام العربية-الهندية إلى أرقام ASCII.

    أمثلة:
    - "٢٠٢٦" تعطي "2026"، و"٥ عناصر" تعطي "5 عناصر".

    العقد: حتمية تمامًا؛ وغير الأرقام لا يُمس.
    """
    _require_text(text)
    output: list = []
    for char in text:
        index = DIGITS_ARABIC.find(char)
        output.append(DIGITS_ASCII[index] if index >= 0 else char)
    return "".join(output)


def has_arabic_digits(text: str) -> bool:
    """يفحص وجود رقم عربي-هندي واحد على الأقل.

    أمثلة:
    - "سنة ٢٠٢٦" تعطي True و"سنة 2026" تعطي False.

    العقد: فحص حتمي نصي خالص.
    """
    _require_text(text)
    for char in text:
        if DIGITS_ARABIC.find(char) >= 0:
            return True
    return False
