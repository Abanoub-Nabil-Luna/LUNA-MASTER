# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم زمن الاستجابة (veio_ping_bucket_label).

يترجم زمن الاستجابة بالمللي ثانية إلى وسم عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: ممتاز وجيد ومقبول ومرتفع.
- الحدود: أقل من 30 ممتازًا، أقل من 80 جيدًا، أقل من 150
  مقبولًا، وما فوق مرتفع.
- المدخل عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["PingBucketError", "PING_LABELS", "ping_bucket_label"]

PING_LABELS = ("ممتاز", "جيد", "مقبول", "مرتفع")


class PingBucketError(ValueError):
    """خطأ وسم الاستجابة — الرسائل عربية للمستخدم."""


def ping_bucket_label(ms):
    """يعيد وسم زمن الاستجابة العربية لمقدار بالمللي ثانية.

    أمثلة:
    - 20 تعطي "ممتاز"، و50 تعطي "جيد"، و100 تعطي "مقبول"،
      و300 تعطي "مرتفع".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(ms, bool) or not isinstance(ms, int):
        raise PingBucketError("الزمن يجب أن يكون عددًا صحيحًا")
    if ms < 0:
        raise PingBucketError("الزمن يجب أن يكون غير سالب")
    if ms < 30:
        return PING_LABELS[0]
    if ms < 80:
        return PING_LABELS[1]
    if ms < 150:
        return PING_LABELS[2]
    return PING_LABELS[3]
