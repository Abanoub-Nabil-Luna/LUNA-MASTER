# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم انتظار الطابور (veio_queue_wait_label).

يترجم زمن الانتظار بالثواني إلى وسم عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: فوري وقصير ومتوسط وطويل.
- الحدود: أقل من 5 فوريًا، أقل من 30 قصيرًا، أقل من 120
  متوسطًا، وما فوق طويل.
- الزمن عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا طابور فعلي.
"""

__all__ = ["QueueWaitError", "QUEUE_WAIT_LABELS", "queue_wait_label"]

QUEUE_WAIT_LABELS = ("فوري", "قصير", "متوسط", "طويل")


class QueueWaitError(ValueError):
    """خطأ وسم الانتظار — الرسائل عربية للمستخدم."""


def queue_wait_label(seconds):
    """يعيد وسم الانتظار العربية لعدد ثوانٍ.

    أمثلة:
    - 2 تعطي "فوري"، و10 تعطي "قصير"، و60 تعطي "متوسط"،
      و300 تعطي "طويل".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise QueueWaitError("الزمن يجب أن يكون عددًا صحيحًا")
    if seconds < 0:
        raise QueueWaitError("الزمن يجب أن يكون غير سالب")
    if seconds < 5:
        return QUEUE_WAIT_LABELS[0]
    if seconds < 30:
        return QUEUE_WAIT_LABELS[1]
    if seconds < 120:
        return QUEUE_WAIT_LABELS[2]
    return QUEUE_WAIT_LABELS[3]
