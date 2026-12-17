# -*- coding: utf-8 -*-
"""وحدة LUNA — تنسيق مفاتيح القوائم (luna_menu_accelerator_format).

يبني ويفكك سطر عنصر قائمة بصيغة "التسمية\tالاختصار" حتميًا —
نصوص خالصة بلا واجهات.

العقد:
- البناء: تسمية غير فارغة + اختصار غير فارغ، مع اقتطاع الفراغات
  من الطرفين لكل منهما، والفاصل محرف جدولة واحد.
- التفكيك: نص بلا جدولة واحدة بالضبط مرفوض برسالة عربية؛
  والنتيجة زوج (التسمية، الاختصار).
- البناء ثم التفكيك يعيدان الأصل المقتطع.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["MenuFormatError", "SEPARATOR", "format_menu_item", "split_menu_item"]


class MenuFormatError(ValueError):
    """خطأ تنسيق القوائم — الرسائل عربية للمستخدم."""


SEPARATOR = "\t"


def _require_label(label) -> str:
    """يفرض تسمية غير فارغة بعد الاقتطاع."""
    if not isinstance(label, str):
        raise MenuFormatError("التسمية يجب أن تكون نصًا، ووصل: " + type(label).__name__)
    stripped = label.strip()
    if stripped == "":
        raise MenuFormatError("التسمية لا يمكن أن تكون فارغة")
    return stripped


def _require_accelerator(accelerator) -> str:
    """يفرض اختصارًا غير فارغ بعد الاقتطاع."""
    if not isinstance(accelerator, str):
        raise MenuFormatError("الاختصار يجب أن يكون نصًا، ووصل: " + type(accelerator).__name__)
    stripped = accelerator.strip()
    if stripped == "":
        raise MenuFormatError("الاختصار لا يمكن أن يكون فارغًا")
    return stripped


def format_menu_item(label: str, accelerator: str) -> str:
    """يبني سطر عنصر قائمة: التسمية ثم جدولة ثم الاختصار.

    أمثلة:
    - ("حفظ", "Ctrl+S") تعطي "حفظ\tCtrl+S".

    العقد: اقتطاع الطرفين للمدخلين؛ وفاصل واحد بالضبط.
    """
    clean_label = _require_label(label)
    clean_accel = _require_accelerator(accelerator)
    return clean_label + SEPARATOR + clean_accel


def split_menu_item(text: str) -> tuple:
    """يفكك سطر عنصر قائمة إلى (التسمية، الاختصار).

    أمثلة:
    - "حفظ\tCtrl+S" تعطي ("حفظ", "Ctrl+S").

    العقد: جدولة واحدة بالضبط؛ وزيادتها أو انعدامها مرفوض.
    """
    if not isinstance(text, str):
        raise MenuFormatError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)
    parts = text.split(SEPARATOR)
    if len(parts) != 2:
        raise MenuFormatError("السطر يجب أن يحتوي جدولة واحدة تفصل التسمية عن الاختصار")
    clean_label = _require_label(parts[0])
    clean_accel = _require_accelerator(parts[1])
    return (clean_label, clean_accel)
