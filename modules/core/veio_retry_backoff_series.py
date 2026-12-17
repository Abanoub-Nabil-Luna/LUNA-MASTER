# -*- coding: utf-8 -*-
"""وحدة VEIO — سلسلة فترات إعادة المحاولة (veio_retry_backoff_series).

يعيد فترة الانتظار بالمحاولات بمضاعفة أُسية بحد أقصى، حتميًا.

العقد:
- الفترة = 2 مرفوعة لرقم المحاولة بحد أقصى 60 ثانية.
- المحاولة صفر تعطي ثانية واحدة؛ والحد يثبت من 60 وما فوق.
- رقم المحاولة عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["BackoffSeriesError", "backoff_seconds", "BACKOFF_CAP_SECONDS"]

BACKOFF_CAP_SECONDS = 60


class BackoffSeriesError(ValueError):
    """خطأ سلسلة إعادة المحاولة — الرسائل عربية للمستخدم."""


def backoff_seconds(attempt):
    """يعيد فترة الانتظار بالمحاولات من صفر، بحد 60 ثانية.

    أمثلة:
    - 0 تعطي 1، و3 تعطي 8، و6 تعطي 60 بالحد، و100 تعطي 60.

    العقد: النتيجة قوة للاثنين أو الحد؛ وغير سالبة حصرًا.
    """
    if isinstance(attempt, bool) or not isinstance(attempt, int):
        raise BackoffSeriesError("رقم المحاولة يجب أن يكون عددًا صحيحًا")
    if attempt < 0:
        raise BackoffSeriesError("رقم المحاولة يجب أن يكون غير سالب")
    value = 1
    for _ in range(attempt):
        value *= 2
        if value >= BACKOFF_CAP_SECONDS:
            return BACKOFF_CAP_SECONDS
    return value
