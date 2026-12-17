# -*- coding: utf-8 -*-
"""وحدة LUNA — جذر اللقب من السوابق (luna_surname_particles).

يزيل سوابق الألقاب العربية مرة واحدة لإيجاد جذر اللقب، حتميًا.

العقد:
- السوابق الثلاثة حصرًا: "بن " و"ابن " وأداة التعريف "ال".
- الإزالة مرة واحدة فقط في الاستدعاء الواحد لا تكرارًا.
- ما لا يبدأ بسابقة يعود كما هو بعد قص الفراغات.
- المدخل نصًا غير فارغ؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["SurnameParticleError", "PARTICLES", "family_core"]

PARTICLES = ("بن ", "ابن ", "ال")


class SurnameParticleError(ValueError):
    """خطأ جذر اللقب — الرسائل عربية للمستخدم."""


def family_core(name):
    """يعيد جذر اللقب بعد إزالة سابقة واحدة إن وُجدت.

    أمثلة:
    - "بن سالم" تعطي "سالم"، و"ابن خالد" تعطي "خالد"، و
      "الخالدي" تعطي "خالدي"، و"سالم" تعطي "سالم".

    العقد: إزالة واحدة حصرًا؛ والنص الفارغ أو الفراغات مرفوض.
    """
    if not isinstance(name, str):
        raise SurnameParticleError("الاسم يجب أن يكون نصًا")
    trimmed = name.strip()
    if trimmed == "":
        raise SurnameParticleError("الاسم يجب أن يكون غير فارغ")
    for prefix in PARTICLES[:2]:
        if trimmed.startswith(prefix):
            rest = trimmed[len(prefix):].strip()
            if rest:
                return rest
    if trimmed.startswith(PARTICLES[2]) and len(trimmed) > 2:
        return trimmed[2:].strip()
    return trimmed
