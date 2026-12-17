# -*- coding: utf-8 -*-
"""وحدة VEIO — درجة مقياس الخط (veio_font_scale_step).

يقرب معامل تكبير الخط إلى أقرب درجة من خمس درجات ثابتة، حتميًا.

العقد:
- الدرجات الخمس حصرًا: 0.75 و0.85 و1.0 و1.15 و1.3.
- التعادل يذهب للدرجة الأصغر.
- المدى المقبول 0.5 إلى 2.0 حصرًا؛ وخارجه مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا خطوط فعلية.
"""

__all__ = ["FontScaleError", "FONT_STEPS", "nearest_font_step"]

FONT_STEPS = (0.75, 0.85, 1.0, 1.15, 1.3)


class FontScaleError(ValueError):
    """خطأ درجة الخط — الرسائل عربية للمستخدم."""


def nearest_font_step(scale):
    """يعيد أقرب درجة للمعامل المطلوب.

    أمثلة:
    - 0.8 تعطي 0.75، و1.08 تعطي 1.0، و2.0 تعطي 1.3.

    العقد: النتيجة من FONT_STEPS حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(scale, bool) or not isinstance(scale, (int, float)):
        raise FontScaleError("المعامل يجب أن يكون عددًا")
    if scale < 0.5 or scale > 2.0:
        raise FontScaleError("المعامل خارج المدى من 0.5 إلى 2.0")
    best = FONT_STEPS[0]
    for step in FONT_STEPS:
        if abs(scale - step) < abs(scale - best):
            best = step
    return best
