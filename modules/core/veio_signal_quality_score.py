# -*- coding: utf-8 -*-
"""وحدة VEIO — نقاط جودة الإشارة (veio_signal_quality_score).

يترجم عدد أعمدة الإشارة من صفر إلى أربعة إلى نقطة من مئة، حتميًا.

العقد:
- التحويل خطي ثابت: كل عمود خمسة وعشرون نقطة.
- الأعمدة عدد صحيح من 0 إلى 4 حصرًا؛ وخارجه مرفوض برسالة
  عربية.
- النقاط من صفر إلى مئة حصرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["SignalScoreError", "SIGNAL_SCORES", "signal_quality_score"]

SIGNAL_SCORES = (0, 25, 50, 75, 100)


class SignalScoreError(ValueError):
    """خطأ نقاط الإشارة — الرسائل عربية للمستخدم."""


def signal_quality_score(bars):
    """يعيد نقاط الجودة من مئة لعدد الأعمدة.

    أمثلة:
    - 0 تعطي 0، و2 تعطي 50، و4 تعطي 100.

    العقد: النتيجة من SIGNAL_SCORES حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(bars, bool) or not isinstance(bars, int):
        raise SignalScoreError("الأعمدة يجب أن تكون عددًا صحيحًا")
    if bars < 0 or bars > 4:
        raise SignalScoreError("الأعمدة خارج المدى من 0 إلى 4")
    return SIGNAL_SCORES[bars]
