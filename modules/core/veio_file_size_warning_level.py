# -*- coding: utf-8 -*-
"""وحدة VEIO — مستوى تحذير حجم الملف (veio_file_size_warning_level).

يصنّف حجم ملف بالبايت إلى مستوى تحذير بحدود حرفية — أرقام
خالصة.

العقد:
- الحدود الحرفية: ≤ 1MB "سليم"، و≤ 10MB "كبير"، و≤ 100MB
  "ضخم"، وما فوق "مرفوض".
- الحجم عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- 1MB = 1048576 بايت بالاصطلاح الثنائي الموثق.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["FileSizeWarningError", "MB", "warning_level"]


class FileSizeWarningError(ValueError):
    """خطأ تحذير الحجم — الرسائل عربية للمستخدم."""


MB = 1048576


def warning_level(size_bytes: int) -> str:
    """يعيد مستوى تحذير الحجم.

    أمثلة:
    - 1048576 تعطي "سليم"، و52428800 تعطي "ضخم"، و104857601 تعطي
      "مرفوض".

    العقد: الحدود شاملة من الأعلى لكل مستوى؛ والنتيجة من الأربعة
    حصرًا.
    """
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int):
        raise FileSizeWarningError("الحجم يجب أن يكون عددًا صحيحًا بالبايت")
    if size_bytes < 0:
        raise FileSizeWarningError("الحجم لا يمكن أن يكون سالبًا")
    if size_bytes <= MB:
        return "سليم"
    if size_bytes <= 10 * MB:
        return "كبير"
    if size_bytes <= 100 * MB:
        return "ضخم"
    return "مرفوض"
