# -*- coding: utf-8 -*-
"""وحدة LUNA — تحليل نسخة إلى صف (luna_version_tuple_parse).

يحوّل نص نسخة رقميًا نقيًا مثل "1.2.10" إلى صف أعداد صحيحة
قابل للمقارنة — بدون بادئات ولا لاحقات.

العقد:
- المقبول: مقطع إلى ثلاثة مقاطع أرقام فقط تفصلها نقاط؛ والمقارنة
  الطبيعية للصفوف تعمل بعدها.
- المقطع الفارغ أو غير الرقمي أو البادئة/اللاحقة الحرفية مرفوضة
  برسالة عربية.
- الصف غير الفارغ دائمًا؛ والمدخل غير النصي مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["VersionParseError", "parse_version"]


class VersionParseError(ValueError):
    """خطأ تحليل النسخة — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise VersionParseError("النسخة يجب أن تكون نصًا، ووصل: " + type(text).__name__)


def parse_version(text: str) -> tuple:
    """يحوّل نص نسخة إلى صف أعداد صحيحة.

    أمثلة:
    - "1.2.10" تعطي (1, 2, 10)، و"5" تعطي (5,)، و"1.0" تعطي (1, 0).

    العقد: أرقام فقط ونقاط فقط؛ وما عداهما رفض صريح.
    """
    _require_text(text)
    stripped = text.strip()
    if stripped == "":
        raise VersionParseError("النسخة لا يمكن أن تكون فارغة")
    parts = stripped.split(".")
    if len(parts) > 3:
        raise VersionParseError("النسخة تتجاوز ثلاثة مقاطع: " + stripped)
    numbers: list = []
    for part in parts:
        if part == "" or not part.isdigit():
            raise VersionParseError("مقطع نسخة غير رقمي: " + repr(part))
        numbers.append(int(part))
    return tuple(numbers)
