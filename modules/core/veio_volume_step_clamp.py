# -*- coding: utf-8 -*-
"""وحدة VEIO — مشبك درجات الصوت (veio_volume_step_clamp).

يحرّك مستوى الصوت بخطوات ثابتة داخل مجال 0..100 مع مشبك على
الطرفين — أرقام خالصة.

العقد:
- الخطوة STEP = 5 حرفيًا؛ والاتجاه "up" أو "down" حرفيًا فقط.
- الأعلى: level + step مشبوكًا عند 100؛ والأسفل: level - step
  مشبوكًا عند 0.
- المستوى الحالي عدد صحيح ضمن 0..100؛ وغير ذلك أو اتجاه غير
  معروف مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["VolumeClampError", "STEP", "volume_step"]


class VolumeClampError(ValueError):
    """خطأ مشبك الصوت — الرسائل عربية للمستخدم."""


STEP = 5


def _require_level(level) -> None:
    """يفرض مستوى صحيحًا ضمن 0..100."""
    if isinstance(level, bool) or not isinstance(level, int):
        raise VolumeClampError("المستوى يجب أن يكون عددًا صحيحًا")
    if level < 0 or level > 100:
        raise VolumeClampError("المستوى خارج النطاق 0..100، ووصل: " + str(level))


def volume_step(level: int, direction: str) -> int:
    """يحرك مستوى الصوت خطوة واحدة مع مشبك الطرفين.

    أمثلة:
    - (95, "up") تعطي 100، و(3, "down") تعطي 0.

    العقد: الاتجاه "up" أو "down" حصرًا؛ والنتيجة دائمًا ضمن
    0..100.
    """
    _require_level(level)
    if not isinstance(direction, str) or direction not in ("up", "down"):
        raise VolumeClampError("الاتجاه يجب أن يكون up أو down")
    if direction == "up":
        return min(100, level + STEP)
    return max(0, level - STEP)
