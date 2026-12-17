# -*- coding: utf-8 -*-
"""وحدة VEIO — توحيد اسم الثيم (veio_theme_name_normalize).

يوحد مرادفات أسماء الثيمات إلى ثلاثة رموز قياسية، حتميًا.

العقد:
- الرموز الثلاثة حصرًا: dark وlight وsystem.
- المرادفات مقبولة بالعربية والإنجليزية مع تطبيع الفراغات
  وحالة الأحرف.
- الاسم غير المعروف مرفوض برسالة عربية لا رمز افتراضي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["ThemeNameError", "CANONICAL_THEMES", "normalize_theme_name"]

CANONICAL_THEMES = ("dark", "light", "system")

_SYNONYMS = {
    "dark": "dark",
    "داكن": "dark",
    "darkmode": "dark",
    "dark_mode": "dark",
    "light": "light",
    "فاتح": "light",
    "lightmode": "light",
    "light_mode": "light",
    "system": "system",
    "النظام": "system",
    "systemmode": "system",
    "system_mode": "system",
}


class ThemeNameError(ValueError):
    """خطأ توحيد اسم الثيم — الرسائل عربية للمستخدم."""


def normalize_theme_name(name):
    """يوحد اسم الثيم إلى رمزه القياسي من الثلاثة.

    أمثلة:
    - "داكن" و"Dark " و"DARK" كلها تعطي "dark".

    العقد: النتيجة من CANONICAL_THEMES حصرًا؛ والمجهول مرفوض.
    """
    if not isinstance(name, str):
        raise ThemeNameError("اسم الثيم يجب أن يكون نصًا")
    key = "".join(name.split()).lower()
    if key in _SYNONYMS:
        return _SYNONYMS[key]
    if key in CANONICAL_THEMES:
        return key
    raise ThemeNameError("اسم الثيم غير معروف: " + name)
