# -*- coding: utf-8 -*-
"""وحدة VEIO — تلميح حبة الحالة (veio_status_pill_tooltip).

يترجم رمز الحالة إلى تلميح عربي ثابت لحبة الحالة، حتميًا.

العقد:
- أربعة رموز حصرًا: ok وwarn وerror وidle، ولكل تلميح ثابت.
- الرمز غير المعروف مرفوض برسالة عربية لا تلميح افتراضي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["StatusTooltipError", "STATUS_TOOLTIPS", "status_tooltip"]

STATUS_TOOLTIPS = {
    "ok": "جاهز — كل شيء بخير",
    "warn": "تنبيه — يحتاج انتباهك",
    "error": "خطأ — يحتاج تدخلًا",
    "idle": "خامل — لا نشاط حاليًا",
}


class StatusTooltipError(ValueError):
    """خطأ تلميح الحالة — الرسائل عربية للمستخدم."""


def status_tooltip(status):
    """يعيد التلميح العربي الثابت لرمز الحالة.

    أمثلة:
    - "ok" تعطي "جاهز — كل شيء بخير".

    العقد: النتيجة من قيم STATUS_TOOLTIPS حصرًا؛ والمجهول مرفوض.
    """
    if not isinstance(status, str):
        raise StatusTooltipError("رمز الحالة يجب أن يكون نصًا")
    if status not in STATUS_TOOLTIPS:
        raise StatusTooltipError("رمز الحالة غير معروف: " + status)
    return STATUS_TOOLTIPS[status]
