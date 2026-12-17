# -*- coding: utf-8 -*-
"""وحدة VEIO — بقايا فترة التهدئة (veio_throttle_cooldown_left).

يحسب ما تبقى من فترة تهدئة من زمن مضى صريح — أرقام خالصة بلا
ساعة.

العقد:
- البقايا = التهدئة ناقص المضى، مصححة إلى صفر؛ وجاهزية عند صفر.
- القرار بالمفاتيح: remaining_ms وready.
- التهدئة والمضى عددان صحيحان غير سالبين؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["CooldownLeftError", "cooldown_left"]


class CooldownLeftError(ValueError):
    """خطأ بقايا التهدئة — الرسائل عربية للمستخدم."""


def _require_non_negative_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير سالب غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise CooldownLeftError(name + " يجب أن يكون عددًا صحيحًا")
    if value < 0:
        raise CooldownLeftError(name + " لا يمكن أن يكون سالبًا")


def cooldown_left(cooldown_ms: int, elapsed_ms: int) -> dict:
    """يحسب بقايا التهدئة من زمن مضى صريح.

    أمثلة:
    - (1000, 400) تعطي remaining_ms=600 مع ready=False، و(1000,
      1000) تعطي 0 مع ready=True.

    العقد: البقايا لا تُسالب؛ والجاهزية عند الصفر حصرًا.
    """
    _require_non_negative_int(cooldown_ms, "التهدئة")
    _require_non_negative_int(elapsed_ms, "المضى")
    remaining = max(0, cooldown_ms - elapsed_ms)
    return {"remaining_ms": remaining, "ready": remaining == 0}
