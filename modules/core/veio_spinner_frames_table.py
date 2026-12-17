# -*- coding: utf-8 -*-
"""وحدة VEIO — جدول أطر مؤشر الانتظار (veio_spinner_frames_table).

جدول حتمي لأطر مؤشر الدوران (spinner) مع دورة بفهرس معامل، وتسلسل
طويل مكرر تلقائيًا — بلا ساعة ولا واجهة: الفهرس ممرر فقط.

العقد:
- الأطر ثابتة في FRAMES بأربعة أطر؛ والفهرس يُطبَّع بالباقي
  (المعامل) فيقبل أي عدد صحيح ≥ 0.
- التسلسل يكرر الدورة تلقائيًا بطول مطلوب ≥ 1 و≤ 1000.
- نوع غير صحيح أو منطقي أو سالب يرفع SpinnerError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List, Tuple

__all__ = ["SpinnerError", "FRAMES", "MAX_SEQUENCE", "frame_at", "sequence", "frames_count"]


class SpinnerError(ValueError):
    """خطأ جدول الأطر — الرسائل عربية للمستخدم."""


FRAMES: Tuple[str, ...] = ("◐", "◓", "◑", "◒")

MAX_SEQUENCE = 1000


def _require_index(index) -> None:
    """يفرض فهرسًا صحيحًا غير سالب دون منطقية."""
    if not isinstance(index, int) or isinstance(index, bool):
        raise SpinnerError("فهرس الإطار يجب أن يكون عددًا صحيحًا")
    if index < 0:
        raise SpinnerError("فهرس الإطار لا يمكن أن يكون سالبًا، ووصل: " + str(index))


def frames_count() -> int:
    """يعيد عدد الأطر في الدورة.

    العقد: الناتج طول FRAMES ثابتًا.
    """
    return len(FRAMES)


def frame_at(index: int) -> str:
    """يعيد إطار الدورة عند فهرس مُطبَّع بالمعامل.

    أمثلة:
    - 0 تعطي أول إطار، و4 تعطي أول إطار مرة أخرى (دورة كاملة).

    العقد: الناتج عنصر من FRAMES دائمًا.
    """
    _require_index(index)
    return FRAMES[index % len(FRAMES)]


def sequence(count: int) -> List[str]:
    """يبني تسلسل أطر بطول مطلوب بالدورة نفسها.

    العقد: طول الناتج = count بالضبط؛ والعناصر تتبع دورة FRAMES
    بالترتيب من الفهرس صفر.
    """
    if not isinstance(count, int) or isinstance(count, bool):
        raise SpinnerError("طول التسلسل يجب أن يكون عددًا صحيحًا")
    if count < 1:
        raise SpinnerError("طول التسلسل يجب أن يكون 1 على الأقل، ووصل: " + str(count))
    if count > MAX_SEQUENCE:
        raise SpinnerError("طول التسلسل يتجاوز الحد " + str(MAX_SEQUENCE))
    return [FRAMES[i % len(FRAMES)] for i in range(count)]
