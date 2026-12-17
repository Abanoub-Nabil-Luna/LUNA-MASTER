# -*- coding: utf-8 -*-
"""وحدة LUNA — تنسيق إزاحة التوقيت (luna_timezone_offset_format).

يصوغ إزاحة توقيت بالدقائق إلى صيغة "±HH:MM" حتمية — أرقام
خالصة بلا ساعة.

العقد:
- الصيغة: إشارة + أو -، ثم ساعتان برقمان، ثم نقطتان، ثم دقيقتان.
- الصفر يعطي "+00:00" دائمًا (إشارة موجبة افتراضية).
- النطاق المدعوم -840..840 دقيقة (UTC±14)؛ وخارجه مرفوض برسالة
  تذكر النطاق.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["OffsetFormatError", "MAX_MINUTES", "format_offset"]


class OffsetFormatError(ValueError):
    """خطأ تنسيق الإزاحة — الرسائل عربية للمستخدم."""


MAX_MINUTES = 840


def format_offset(minutes: int) -> str:
    """يصوغ إزاحة التوقيت بالدقائق إلى "±HH:MM".

    أمثلة:
    - 330 تعطي "+05:30"، و-120 تعطي "-02:00"، و0 تعطي "+00:00".

    العقد: الحشو الصفري للساعات والدقائق إلزامي؛ والإشارة موجبة
    للصفر والإيجابي وسالبة للسالب.
    """
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise OffsetFormatError("الإزاحة يجب أن تكون عددًا صحيحًا بالدقائق")
    if minutes < -MAX_MINUTES or minutes > MAX_MINUTES:
        raise OffsetFormatError(
            "الإزاحة خارج النطاق -840..840 دقيقة، ووصل: " + str(minutes)
        )
    sign = "-" if minutes < 0 else "+"
    absolute = abs(minutes)
    hours = absolute // 60
    rest = absolute % 60
    return sign + str(hours).zfill(2) + ":" + str(rest).zfill(2)
