# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم قناة التحديث (veio_update_channel_label).

يترجم رمز قناة التحديث إلى وسم عربي ثابت، حتميًا.

العقد:
- القنوات الثلاث حصرًا: stable وbeta وdev بأوسمة عربية.
- الرمز غير المعروف مرفوض برسالة عربية لا وسم افتراضي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["UpdateChannelError", "CHANNEL_LABELS", "update_channel_label"]

CHANNEL_LABELS = {
    "stable": "مستقر",
    "beta": "تجريبي",
    "dev": "تطويري",
}


class UpdateChannelError(ValueError):
    """خطأ وسم القناة — الرسائل عربية للمستخدم."""


def update_channel_label(channel):
    """يعيد الوسم العربي لقناة التحديث.

    أمثلة:
    - "stable" تعطي "مستقر"، و"dev" تعطي "تطويري".

    العقد: النتيجة من قيم CHANNEL_LABELS حصرًا؛ والمجهول مرفوض.
    """
    if not isinstance(channel, str):
        raise UpdateChannelError("رمز القناة يجب أن يكون نصًا")
    if channel not in CHANNEL_LABELS:
        raise UpdateChannelError("قناة غير معروفة: " + channel)
    return CHANNEL_LABELS[channel]
