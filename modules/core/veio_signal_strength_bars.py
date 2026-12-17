# -*- coding: utf-8 -*-
"""وحدة VEIO — أعمدة قوة الإشارة (veio_signal_strength_bars).

يحوّل نسبة قوة إشارة صريحة إلى عدد أعمدة عرض من أربعة — أرقام
خالصة.

العقد:
- الأعمدة الكلية BAR_COUNT = 4 حرفيًا.
- الحدود الحرفية: ≤ 10 أعمدة 0، و≤ 35 عمودًا واحدًا، و≤ 60
  عمودين، و≤ 85 ثلاثة، وما فوق أربعة.
- النسبة عدد صحيح ضمن 0..100؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قراءة شبكة.
"""

__all__ = ["SignalBarsError", "BAR_COUNT", "signal_bars"]


class SignalBarsError(ValueError):
    """خطأ أعمدة الإشارة — الرسائل عربية للمستخدم."""


BAR_COUNT = 4


def signal_bars(percent: int) -> int:
    """يعيد عدد أعمدة الإشارة للنسبة.

    أمثلة:
    - 0 تعطي 0، و36 تعطي 2، و90 تعطي 4.

    العقد: الحدود شاملة من الأعلى لكل مستوى؛ والنتيجة 0..4.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise SignalBarsError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise SignalBarsError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    if percent <= 10:
        return 0
    if percent <= 35:
        return 1
    if percent <= 60:
        return 2
    if percent <= 85:
        return 3
    return 4
