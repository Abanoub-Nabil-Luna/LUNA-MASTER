# -*- coding: utf-8 -*-
"""وحدة VEIO — قطاعات حلقة التقدم (veio_progress_ring_segments).

يقسم تقدمًا نسبيًا إلى عدد قطاعات حلقة ثابت مع القطاعات المملوءة
— أرقام خالصة.

العقد:
- القطاعات الكلية SECTOR_COUNT = 8 حرفيًا.
- المملوء = تقدم النسبة × 8 مقرّبًا لأسفل، مع قاعدة خاصة: نسبة
  موجبة أقل من قطاع واحد تملأ قطاعًا واحدًا (لا حلقة فارغة ظالمًا)،
  والصفر يملأ صفرًا.
- القرار بالمفاتيح: filled وempty وtotal.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["RingSegmentsError", "SECTOR_COUNT", "ring_segments"]


class RingSegmentsError(ValueError):
    """خطأ قطاعات الحلقة — الرسائل عربية للمستخدم."""


SECTOR_COUNT = 8


def ring_segments(percent: float) -> dict:
    """يقسم نسبة تقدم إلى قطاعات حلقة.

    أمثلة:
    - 50 تعطي filled=4، و5 تعطي filled=1 (حد أدنى للموجب)، و0
      تعطي filled=0.

    العقد: filled + empty = total دائمًا؛ والنسبة ضمن 0..100.
    """
    if isinstance(percent, bool) or not isinstance(percent, (int, float)):
        raise RingSegmentsError("النسبة يجب أن تكون عددًا")
    if percent < 0 or percent > 100:
        raise RingSegmentsError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    filled = int((percent / 100.0) * SECTOR_COUNT)
    if percent > 0 and filled == 0:
        filled = 1
    return {"filled": filled, "empty": SECTOR_COUNT - filled, "total": SECTOR_COUNT}
