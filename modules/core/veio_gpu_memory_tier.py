# -*- coding: utf-8 -*-
"""وحدة VEIO — فئة ذاكرة الرسوميات (veio_gpu_memory_tier).

يترجم حجم ذاكرة البطاقة الرسومية بالجيجابايت إلى فئة عربية
ثابتة، حتميًا.

العقد:
- الفئات الأربع حصرًا: أساسي ومتوسط وعالٍ وفائق.
- الحدود: أقل من 4 أساسيًا، أقل من 8 متوسطًا، أقل من 16
  عاليًا، وما فوق فائق.
- الحجم عدد صحيح موجب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا بطاقة فعلية.
"""

__all__ = ["GpuMemoryError", "GPU_MEMORY_TIERS", "gpu_memory_tier"]

GPU_MEMORY_TIERS = ("أساسي", "متوسط", "عالٍ", "فائق")


class GpuMemoryError(ValueError):
    """خطأ فئة الذاكرة — الرسائل عربية للمستخدم."""


def gpu_memory_tier(vram_gb):
    """يعيد فئة الذاكرة العربية لحجم بالجيجابايت.

    أمثلة:
    - 2 تعطي "أساسي"، و6 تعطي "متوسط"، و12 تعطي "عالٍ"،
      و24 تعطي "فائق".

    العقد: النتيجة من الفئات الأربع حصرًا؛ والصفر والسالب مرفوضان.
    """
    if isinstance(vram_gb, bool) or not isinstance(vram_gb, int) or vram_gb <= 0:
        raise GpuMemoryError("الحجم يجب أن يكون عددًا صحيحًا موجبًا")
    if vram_gb < 4:
        return GPU_MEMORY_TIERS[0]
    if vram_gb < 8:
        return GPU_MEMORY_TIERS[1]
    if vram_gb < 16:
        return GPU_MEMORY_TIERS[2]
    return GPU_MEMORY_TIERS[3]
