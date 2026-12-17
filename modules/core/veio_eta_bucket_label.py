# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم زمن الانتهاء المتوقع (veio_eta_bucket_label).

يترجم زمن انتظار بالثواني إلى وسم مدة عربي ثابت، حتميًا.

العقد:
- الأوسمة الثلاثة حصرًا: أقل من دقيقة وأقل من ساعة وساعة
  أو أكثر.
- الحدود: أقل من 60 ثانية، ثم أقل من 3600، وما فوق.
- الزمن عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["EtaBucketError", "ETA_LABELS", "eta_bucket_label"]

ETA_LABELS = ("أقل من دقيقة", "أقل من ساعة", "ساعة أو أكثر")


class EtaBucketError(ValueError):
    """خطأ وسم الانتهاء — الرسائل عربية للمستخدم."""


def eta_bucket_label(seconds):
    """يعيد وسم المدة العربية لعدد ثوانٍ.

    أمثلة:
    - 30 تعطي "أقل من دقيقة"، و600 تعطي "أقل من ساعة"، و
      7200 تعطي "ساعة أو أكثر".

    العقد: النتيجة من الأوسمة الثلاثة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise EtaBucketError("الزمن يجب أن يكون عددًا صحيحًا")
    if seconds < 0:
        raise EtaBucketError("الزمن يجب أن يكون غير سالب")
    if seconds < 60:
        return ETA_LABELS[0]
    if seconds < 3600:
        return ETA_LABELS[1]
    return ETA_LABELS[2]
