# -*- coding: utf-8 -*-
"""وحدة VEIO — حلّ تعارض أسماء الملفات (veio_filename_collision_resolver).

عند تصدير ملف باسم موجود مسبقًا، تختار هذه الوحدة اسمًا فريدًا حتميًا
بإلحاق (2) ثم (3) وهكذا، مع الحفاظ على الامتداد، وتخطيط دفعات أسماء
دفعًا واحدًا بلا تعارض بينها.

العقد:
- المدخلات: اسم مطلوب نصي، ومجموعة موجودة، وحد محاولات صحيح ≥ 1.
- الناتج حتمي: نفس المدخلات تعطي نفس التسلسل دائمًا.
- الاسم الفارغ أو نوع غير صالح أو حد محاولات غير صحيح يرفعه
  CollisionError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا عمليات نظام ولا ملفات.
"""

from typing import Iterable, List, Tuple

__all__ = ["CollisionError", "split_name", "resolve_name", "plan_batch"]


class CollisionError(ValueError):
    """خطأ تعارض الأسماء — الرسائل عربية للمستخدم."""


def _require_text(name) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(name, str):
        raise CollisionError("الاسم المطلوب يجب أن يكون نصًا، ووصل: " + type(name).__name__)


def split_name(name: str) -> Tuple[str, str]:
    """يقسم الاسم إلى (الجذر، الامتداد) حيث الامتداد يبدأ بنقطة.

    العقد: الجذر + الامتداد = الاسم الأصلي؛ والملفات المخفية مثل
    ".gitignore" تعامل بلا امتداد.
    """
    _require_text(name)
    dot = name.rfind(".")
    if dot <= 0:
        return name, ""
    return name[:dot], name[dot:]


def resolve_name(desired: str, existing: Iterable[str], max_tries: int = 1000) -> str:
    """يعيد اسمًا فريدًا غير موجود في الموجود سابقًا.

    أمثلة:
    - "a.txt" غير موجود يعود كما هو.
    - "a.txt" موجود يعطي "a (2).txt" ثم "a (3).txt" وهكذا.

    العقد: الناتج ليس في existing؛ وأول مرشح حتمي بالترتيب (2)، (3)…؛
    ونفاد المحاولات يرفع CollisionError.
    """
    _require_text(desired)
    if not desired:
        raise CollisionError("الاسم المطلوب فارغ")
    if not isinstance(max_tries, int) or isinstance(max_tries, bool) or max_tries < 1:
        raise CollisionError("حد المحاولات يجب أن يكون عددًا صحيحًا 1 على الأقل")
    pool = existing if isinstance(existing, (set, frozenset)) else set(existing)
    if desired not in pool:
        return desired
    stem, ext = split_name(desired)
    for n in range(2, max_tries + 2):
        candidate = stem + " (" + str(n) + ")" + ext
        if candidate not in pool:
            return candidate
    raise CollisionError("تعذر إيجاد اسم فريد خلال " + str(max_tries) + " محاولة للاسم: " + desired)


def plan_batch(desired_list: List[str], existing: Iterable[str], max_tries: int = 1000) -> List[str]:
    """يخطط دفعة أسماء نهائية فريدة، كل واحدة تحسب مع ما قبلها.

    العقد: النواتج كلها فريدة وغير موجودة في existing؛ وترتيبها يطابق
    ترتيب المدخلات؛ وقائمة غير صحيحة النوع مرفوضة.
    """
    if not isinstance(desired_list, (list, tuple)):
        raise CollisionError("الدفعة المطلوبة يجب أن تكون قائمة أو صفًا")
    pool = set(existing) if not isinstance(existing, (set, frozenset)) else set(existing)
    planned: List[str] = []
    for name in desired_list:
        resolved = resolve_name(name, pool, max_tries)
        planned.append(resolved)
        pool.add(resolved)
    return planned

