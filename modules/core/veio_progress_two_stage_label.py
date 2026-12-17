# -*- coding: utf-8 -*-
"""وحدة VEIO — تسمية مرحلة التقدم (veio_progress_two_stage_label).

يصنف نسبة التقدم إلى مرحلة عربية بحدود حرفية: تحضير حتى 49،
معالجة حتى 89، إنهاء حتى 100 — أرقام خالصة.

العقد:
- الحدود: 0..49 "تحضير"، 50..89 "معالجة"، 90..100 "إنهاء".
- النسبة عدد صحيح ضمن 0..100؛ وخارجها أو غير الصحيح مرفوض
  برسالة عربية.
- جدول الثوابت THRESHOLDS موثق ومكتوب حرفيًا.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["StageLabelError", "THRESHOLDS", "stage_label"]


class StageLabelError(ValueError):
    """خطأ تسمية المرحلة — الرسائل عربية للمستخدم."""


THRESHOLDS: Dict[str, int] = {
    "تحضير": 50,
    "معالجة": 90,
    "إنهاء": 101,
}


def stage_label(percent: int) -> str:
    """يعيد اسم المرحلة العربية لنسبة التقدم.

    أمثلة:
    - 0 و49 تعطي "تحضير"، و50 و89 تعطي "معالجة"، و90 و100 تعطي
      "إنهاء".

    العقد: الحدود شاملة من الأعلى لكل مرحلة؛ والنتيجة من الأسماء
    الثلاثة حصرًا.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise StageLabelError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise StageLabelError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    if percent < THRESHOLDS["تحضير"]:
        return "تحضير"
    if percent < THRESHOLDS["معالجة"]:
        return "معالجة"
    return "إنهاء"
