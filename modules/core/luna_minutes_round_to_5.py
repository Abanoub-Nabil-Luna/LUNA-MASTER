# -*- coding: utf-8 -*-
"""وحدة LUNA — تقريب الدقائق لأقرب خمسة (luna_minutes_round_to_5).

يقرب عدد دقائق 0 إلى 59 إلى أقرب مضاعف للخمسة، حتميًا.

العقد:
- التقريب لأقرب مضاعف: الباقي 3 أو أكثر يرفع للأعلى.
- الناتج 60 يلتف إلى صفر لأن الساعة تدور.
- المدخل عدد صحيح من 0 إلى 59 حصرًا؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة نظام.
"""

__all__ = ["MinutesRoundError", "round_to_5"]


class MinutesRoundError(ValueError):
    """خطأ تقريب الدقائق — الرسائل عربية للمستخدم."""


def round_to_5(minutes):
    """يعيد الدقائق مقربة لأقرب مضاعف للخمسة داخل الساعة.

    أمثلة:
    - 0 تعطي 0، و3 تعطي 5، و57 تعطي 55، و58 تعطي 0 بالالتفاف.

    العقد: النتيجة مضاعف للخمسة من 0 إلى 55 حصرًا.
    """
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise MinutesRoundError("الدقائق يجب أن تكون عددًا صحيحًا")
    if minutes < 0 or minutes > 59:
        raise MinutesRoundError("الدقائق خارج المدى من 0 إلى 59")
    quotient = minutes // 5
    remainder = minutes % 5
    if remainder >= 3:
        quotient += 1
    result = quotient * 5
    if result == 60:
        return 0
    return result
