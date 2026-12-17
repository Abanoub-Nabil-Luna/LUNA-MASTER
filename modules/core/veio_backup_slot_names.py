# -*- coding: utf-8 -*-
"""وحدة VEIO — أسماء خانات النسخ الاحتياطي (veio_backup_slot_names).

مولّد أسماء حتمي لخانات النسخ الاحتياطي: الرئيسي والتواريخ
المرقمة — نصوص خالصة بلا ملفات.

العقد:
- الخانة 0 اسمها "النسخة الرئيسية"؛ والخانات 1..N أسماؤها
  "نسخة احتياطية N".
- N ضمن 0..12 حصرًا؛ وخارجه مرفوض برسالة تذكر النطاق.
- slot_list(n) يعيد أسماء الخانات 0..n-1 بترتيبها.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["BackupSlotError", "PRIMARY_SLOT_NAME", "MAX_SLOT", "slot_name", "slot_list"]


class BackupSlotError(ValueError):
    """خطأ خانات النسخ — الرسائل عربية للمستخدم."""


PRIMARY_SLOT_NAME = "النسخة الرئيسية"
MAX_SLOT = 12


def _require_index(index) -> None:
    """يفرض فهرس خانة صحيحًا ضمن 0..12."""
    if isinstance(index, bool) or not isinstance(index, int):
        raise BackupSlotError("رقم الخانة يجب أن يكون عددًا صحيحًا")
    if index < 0 or index > MAX_SLOT:
        raise BackupSlotError("رقم الخانة خارج النطاق 0..12، ووصل: " + str(index))


def slot_name(index: int) -> str:
    """يعيد اسم الخانة بالعربية.

    أمثلة:
    - 0 تعطي "النسخة الرئيسية"، و3 تعطي "نسخة احتياطية 3".

    العقد: الصفر رئيسية حصرًا؛ والبقية مرقمة من 1 منطقيًا في
    الاسم كما في الفهرس.
    """
    _require_index(index)
    if index == 0:
        return PRIMARY_SLOT_NAME
    return "نسخة احتياطية " + str(index)


def slot_list(count: int) -> list:
    """يعيد أسماء الخانات من 0 إلى count-1.

    أمثلة:
    - 3 تعطي ["النسخة الرئيسية", "نسخة احتياطية 1", "نسخة احتياطية 2"].

    العدد: الصفر يعطي قائمة فارغة؛ والعدد ضمن 0..13 لأن آخر
    فهرس 12.
    """
    if isinstance(count, bool) or not isinstance(count, int):
        raise BackupSlotError("العدد يجب أن يكون عددًا صحيحًا")
    if count < 0 or count > MAX_SLOT + 1:
        raise BackupSlotError("العدد خارج النطاق 0..13، ووصل: " + str(count))
    return [slot_name(index) for index in range(count)]
