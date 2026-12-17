# -*- coding: utf-8 -*-
"""وحدة VEIO — سياسة تدوير ملفات السجل (veio_log_rotation_policy).

تقرر متى يُدوَّر ملف السجل الحالي ويُؤرشف باسم مرقّم، وتحسب الفهرس
التالي من الأرشيف الموجود — كل ذلك بقراءة أرقام ممررة فقط، بلا ساعة
ولا نظام ملفات.

العقد:
- الأحجام والعدود أعداد صحيحة ≥ 0؛ والحدود أعداد صحيحة ≥ 1.
- القرار حتمي: نفس المدخلات تعطي نفس القرار ونفس السبب دائمًا.
- نوع غير صحيح أو قيمة سالبة أو فهرس خارج 1..9999 يرفع
  LogRotationError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا عمليات نظام.
"""

from typing import Iterable, List

__all__ = ["LogRotationError", "ARCHIVE_SUFFIX", "decide_rotate", "archived_name", "next_archive_index", "rotation_plan"]


class LogRotationError(ValueError):
    """خطأ سياسة تدوير السجل — الرسائل عربية للمستخدم."""


# لاحقة الأرشيف: القاعدة + "." + أربعة أرقام + هذا الامتداد.
ARCHIVE_SUFFIX = ".log"


def _require_count(value, name: str, minimum: int) -> None:
    """يرفض غير الصحيح أو القيم المنطقية أو ما دون الحد الأدنى."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise LogRotationError("قيمة " + name + " يجب أن تكون عددًا صحيحًا")
    if value < minimum:
        raise LogRotationError("قيمة " + name + " يجب أن تكون ≥ " + str(minimum) + "، ووصلت: " + str(value))


def decide_rotate(size_bytes: int, max_bytes: int, line_count: int, max_lines: int) -> dict:
    """يقرر التدوير حسب الحجم أو عدد الأسطر أو كليهما.

    أمثلة:
    - حجم 2000 بحد 1000 يسوّر بسبب size حتى لو الأسطر قليلة.
    - أسطر 500 بحد 500 يسوّر بسبب lines.

    العقد: rotate=True فقط عندما size_bytes ≥ max_bytes أو line_count
    ≥ max_lines؛ وسبب واحد صريح من: size أو lines أو size+lines أو none.
    """
    _require_count(size_bytes, "حجم الملف", 0)
    _require_count(max_bytes, "حد الحجم", 1)
    _require_count(line_count, "عدد الأسطر", 0)
    _require_count(max_lines, "حد الأسطر", 1)
    size_hit = size_bytes >= max_bytes
    lines_hit = line_count >= max_lines
    if size_hit and lines_hit:
        reason = "size+lines"
    elif size_hit:
        reason = "size"
    elif lines_hit:
        reason = "lines"
    else:
        reason = "none"
    return {"rotate": size_hit or lines_hit, "reason": reason}


def archived_name(base: str, index: int) -> str:
    """يبني اسم أرشيف بصيغة base.NNNN.log بأربعة أرقام مبطنة بأصفار.

    العقد: الفهرس بين 1 و9999؛ والاسم الناتج يطابق نمط الأرشفة الذي
    يفكه next_archive_index.
    """
    if not isinstance(base, str) or not base:
        raise LogRotationError("قاعدة الاسم يجب أن تكون نصًا غير فارغ")
    _require_count(index, "فهرس الأرشيف", 1)
    if index > 9999:
        raise LogRotationError("فهرس الأرشيف يتجاوز 9999")
    return base + "." + format(index, "04d") + ARCHIVE_SUFFIX


def _parse_archive_index(name: str, base: str):
    """يفك فهرس اسم أرشيف أو يعيد None إن لم يطابق النمط."""
    prefix = base + "."
    if not name.startswith(prefix):
        return None
    rest = name[len(prefix):]
    if not rest.endswith(ARCHIVE_SUFFIX):
        return None
    digits = rest[: -len(ARCHIVE_SUFFIX)]
    if len(digits) != 4 or not digits.isdigit():
        return None
    return int(digits)


def next_archive_index(base: str, existing: Iterable[str]) -> int:
    """يعيد فهرس الأرشيف التالي بعد أكبر فهرس موجود، أو 1 إن لا أرشيف.

    العقد: الأسماء غير المطابقة للنمط تُتجاهل بصمت؛ والناتج أكبر من كل
    الفهارس المطابقة بواحد.
    """
    if not isinstance(base, str) or not base:
        raise LogRotationError("قاعدة الاسم يجب أن تكون نصًا غير فارغ")
    highest = 0
    for name in existing:
        if not isinstance(name, str):
            raise LogRotationError("أسماء الأرشيف يجب أن تكون نصوصًا")
        found = _parse_archive_index(name, base)
        if found is not None and found > highest:
            highest = found
    return highest + 1


def rotation_plan(base: str, existing: Iterable[str]) -> List[str]:
    """يعرض خطة ترتيب الأرشيفات الموجودة فهرسيًا تصاعديًا.

    العقد: الناتج يحوي الأسماء المطابقة فقط بترتيب فهرسي تصاعدي، بلا
    تكرار.
    """
    pairs: List[tuple] = []
    for name in existing:
        found = _parse_archive_index(name, base)
        if found is not None:
            pairs.append((found, name))
    pairs.sort()
    ordered: List[str] = []
    for _index, name in pairs:
        if name not in ordered:
            ordered.append(name)
    return ordered

