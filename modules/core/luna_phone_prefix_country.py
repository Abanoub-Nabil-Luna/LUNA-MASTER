# -*- coding: utf-8 -*-
"""وحدة LUNA — دول مقدمات الهاتف (luna_phone_prefix_country).

جدول حرفي من مقدمات دولية معروفة إلى أسماء الدول بالعربية —
نصوص خالصة.

العقد:
- المقدمات المدعومة حرفيًا: +20 مصر، +966 السعودية، +971
  الإمارات، +962 الأردن، +974 قطر.
- country_for_prefix يعيد اسم الدولة أو None (لا خطأ)؛ والقبول
  مع أو بدون "+" وبعد الاقتطاع.
- غير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["PhonePrefixError", "PREFIX_COUNTRIES", "normalize_prefix", "country_for_prefix"]


class PhonePrefixError(ValueError):
    """خطأ مقدمات الهاتف — الرسائل عربية للمستخدم."""


PREFIX_COUNTRIES = {
    "+20": "مصر",
    "+966": "السعودية",
    "+971": "الإمارات",
    "+962": "الأردن",
    "+974": "قطر",
}


def _require_text(value) -> None:
    """يفرض نصًا."""
    if not isinstance(value, str):
        raise PhonePrefixError("المقدمة يجب أن تكون نصًا، ووصل: " + type(value).__name__)


def normalize_prefix(prefix: str) -> str:
    """يطبّع المقدمة: "+" إلزاميًا في البداية.

    أمثلة:
    - "20" تعطي "+20"، و" +966 " تعطي "+966".

    العقد: الاقتطاع ثم ضمان علامة الزائد؛ والمدخل الفارغ مرفوض.
    """
    _require_text(prefix)
    stripped = prefix.strip()
    if stripped == "":
        raise PhonePrefixError("المقدمة لا يمكن أن تكون فارغة")
    if stripped.startswith("+"):
        return stripped
    return "+" + stripped


def country_for_prefix(prefix: str):
    """يعيد اسم الدولة للمقدمة أو None.

    أمثلة:
    - "+20" تعطي "مصر"، و"+999" تعطي None.

    العقد: المطابقة بعد التطبيع حصرًا؛ وغير المعروف ليس خطأ.
    """
    _require_text(prefix)
    normalized = normalize_prefix(prefix)
    return PREFIX_COUNTRIES.get(normalized)
