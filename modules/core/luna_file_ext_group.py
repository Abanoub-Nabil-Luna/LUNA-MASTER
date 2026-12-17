# -*- coding: utf-8 -*-
"""وحدة LUNA — مجموعة امتداد الملف (luna_file_ext_group).

يصنّف امتداد ملف إلى مجموعة عربية ثابتة، حتميًا.

العقد:
- المجموعات: صور ومستندات وصوت ونصوص وأخرى.
- الامتداد يُقبل بنقطة أو بدونها وبأي حالة أحرف.
- امتداد "بدون امتداد" يعطي "أخرى" لا خطأ.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات فعلية.
"""

__all__ = ["FileExtGroupError", "EXT_GROUPS", "extension_group"]

_GROUPS = {
    "png": "صور", "jpg": "صور", "jpeg": "صور", "gif": "صور", "webp": "صور",
    "pdf": "مستندات", "docx": "مستندات", "xlsx": "مستندات", "pptx": "مستندات",
    "mp3": "صوت", "wav": "صوت", "ogg": "صوت",
    "txt": "نصوص", "md": "نصوص",
}


EXT_GROUPS = dict(_GROUPS)


class FileExtGroupError(ValueError):
    """خطأ مجموعة الامتداد — الرسائل عربية للمستخدم."""


def extension_group(name):
    """يعيد المجموعة العربية لامتداد الملف.

    أمثلة:
    - "photo.png" و".PNG" و"png" كلها تعطي "صور".

    العقد: النتيجة من أسماء المجموعات الخمسة حصرًا؛ والمجهول
    يعطي "أخرى" لا خطأ.
    """
    if not isinstance(name, str):
        raise FileExtGroupError("الاسم يجب أن يكون نصًا")
    trimmed = name.strip().lower()
    if trimmed.startswith("."):
        trimmed = trimmed[1:]
    if "." in trimmed:
        trimmed = trimmed.rsplit(".", 1)[1]
    return EXT_GROUPS.get(trimmed, "أخرى")
